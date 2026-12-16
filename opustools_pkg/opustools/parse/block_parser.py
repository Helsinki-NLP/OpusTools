import sys

import xml.parsers.expat
from ..util import file_open


class BlockParserError(Exception):

    def __init__(self, message):
        """Raise error when block parsing fails.

        Arguments:
        message -- Error message to be printed
        """
        self.message = message

class Block:

    def __init__(self, parent=None, name=None, data='', attributes=None):
        """Xml block instance held in memory by BlockParser"""
        self.parent = parent
        self.name = name
        self.data = data
        self.attributes = attributes

    def get_raw_tag(self):
        astrings = ['{k}="{v}"'.format(k=k, v=v)
                for k, v in self.attributes.items()]
        tag_content = ' '.join([self.name]+astrings)
        if self.data == '':
            return '<{tag_content} />'.format(
                    tag_content=tag_content, name=self.name)
        else:
            return '<{tag_content}>{data}</{name}>'.format(
                    tag_content=tag_content, data=self.data, name=self.name)

    def __str__(self):
        parent_name = None
        if self.parent:
            parent_name = self.parent.name
        return ('name: {name}, data: {data}, attributes: {attributes}, '
            'parent: {parent}'.format(name=self.name, data=repr(self.data),
                attributes=self.attributes, parent=parent_name))

class BlockParser:

    def __init__(self, document, data_tag=None, doc_size=-1, len_name=-1):
        """Parse an xml document line by line removing each element
        from memory as soon as its end tag is found.

        Positional arguments:
        document -- Xml document to be parsed
        data_tag -- Tag for which char data is updated
        """

        self.document = document
        self.display_name = getattr(
            document, 'display_name', getattr(document, 'name', '<stream>'))
        self.data_tag = data_tag
        self.len_name = len_name
        self.block = Block(name='root')
        self.completeBlocks = []

        if doc_size == -1:
            print(f'Measuring file "{self.display_name[:self.len_name]}" ...',
                  end="\r", file=sys.stderr)
            self.document.seek(0, 2)
            self.doc_size = self.document.tell()
            self.document.seek(0)
        else:
            self.doc_size = doc_size

        def start_element(name, attrs):
            """Update current block"""
            sub_block = Block(parent=self.block, name=name, attributes=attrs)
            self.block = sub_block

        def end_element(name):
            """Update complete blocks, and move up one level on block tree"""
            self.completeBlocks.append(self.block)
            self.block = self.block.parent

        def char_data(data):
            """Update current block's character data"""
            if self.block.name == self.data_tag:
                self.block.data += data

        self.p = xml.parsers.expat.ParserCreate()

        self.p.StartElementHandler = start_element
        self.p.EndElementHandler = end_element
        if data_tag:
            self.p.CharacterDataHandler = char_data

    def parse_line(self, line):
        try:
            self.p.Parse(line)
        except xml.parsers.expat.ExpatError as e:
            self.close_document()
            raise BlockParserError(
                "Document '{document}' could not be parsed: "
                "{error}".format(
                    document=self.display_name, error=e.args[0]))

    def close_document(self):
        self.document.close()

    def report_progress(self, cur_pos):
        name = self.display_name[:self.len_name]
        if self.doc_size > 0:
            progress = round(cur_pos/self.doc_size*100, 2)
            message = f'Parsing file "{name}" ... {progress}%'
        elif cur_pos == 0:
            message = f'Parsing stream "{name}" ...'
        else:
            message = f'Parsing stream "{name}" ... {cur_pos:,} characters processed'
        print(f'\x1b[2K{message}', end="\r", file=sys.stderr)

    def get_complete_blocks(self, cur_pos, verbose=False):
        """
        Read lines until one or more end tags are found on a single line,
        and return the block trees corresponding to those end tags.

        cur_pos -- Current position in file
        verbose -- Print progress messages
        """

        progress_interval = (
            max(self.doc_size // 100, 10_000)
            if self.doc_size > 0 else 1_000_000)
        next_progress = (cur_pos // progress_interval + 1) * progress_interval
        if verbose and cur_pos == 0:
            self.report_progress(cur_pos)

        for line in self.document:
            cur_pos += len(line)
            if verbose and cur_pos >= next_progress:
                self.report_progress(cur_pos)
                next_progress = (cur_pos // progress_interval + 1) * progress_interval
            self.parse_line(line)
            if len(self.completeBlocks) > 0:
                ret_blocks = self.completeBlocks
                self.completeBlocks = []
                return ret_blocks, cur_pos
        if verbose:
            self.report_progress(cur_pos)
        return None, cur_pos

    @staticmethod
    def tag_in_parents(tag, block):
        """Check if given tag is in blocks parents"""
        while block:
            if block.name == tag:
                return block
            block = block.parent
        return None
