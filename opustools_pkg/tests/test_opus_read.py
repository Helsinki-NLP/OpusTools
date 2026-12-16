import logging
import os
import unittest
from unittest import mock
import io
import sys
import gzip
import json
import shutil
import zipfile
import tempfile

from opustools import OpusRead, OpusGet
from opustools.parse.alignment_parser import AlignmentParserError


def pairPrinterToVariable(**kwargs):
    old_stdout = sys.stdout
    printout = io.StringIO()
    sys.stdout = printout
    oprinter = OpusRead(**kwargs)
    oprinter.printPairs()
    sys.stdout = old_stdout
    return printout.getvalue()


def add_to_root_dir(corpus=None, source=None, target=None,
                    version='latest', preprocess=None, root_dir=None):

    OpusGet(directory=corpus, source=source, target=target, release=version,
            preprocess=preprocess, download_dir=root_dir, suppress_prompts=True,
            database='tests/testdata.db').get_files()

    source_zip = '{corpus}_{version}_{preprocess}_{source}.zip'.format(
        corpus=corpus, version=version, preprocess=preprocess, source=source)
    os.rename(os.path.join(root_dir, source_zip),
              os.path.join(root_dir, corpus, version, preprocess, source+'.zip'))

    target_zip = '{corpus}_{version}_{preprocess}_{target}.zip'.format(
        corpus=corpus, version=version, preprocess=preprocess, target=target)
    os.rename(os.path.join(root_dir, target_zip),
              os.path.join(root_dir, corpus, version, preprocess, target+'.zip'))

    alignment_xml = ('{corpus}_{version}_{preprocess}_{source}-'
                     '{target}.xml.gz').format(corpus=corpus, version=version,
                                               preprocess='xml', source=source, target=target)
    os.rename(os.path.join(root_dir, alignment_xml),
              os.path.join(root_dir, corpus, version, 'xml',
                           source+'-'+target+'.xml.gz'))


OPUS_TEMP = 'tmp_opus_read_temp'
OPUS_ROOT = 'tmp_opus_read_root'


class TestOpusRead(unittest.TestCase):

    @classmethod
    def setUpClass(self):
        if ('OPUS_TEST_SAVE' in os.environ.keys() and
            os.path.exists(os.path.join(os.environ['OPUS_TEST_SAVE'], OPUS_TEMP))):
            self.tempdir1 = os.path.join(os.environ['OPUS_TEST_SAVE'], OPUS_TEMP)
        else:
            self.tempdir1 = tempfile.mkdtemp()
            os.mkdir(os.path.join(self.tempdir1, 'test_files'))

            os.makedirs(os.path.join(self.tempdir1, 'RF', 'xml', 'en'))
            with open(os.path.join(self.tempdir1, 'RF', 'xml', 'en',
                                   '1996.xml'), 'w') as f:
                f.write('<?xml version=\'1.0\' encoding=\'utf-8\'?>\n<text>'
                        '<head>\n<meta id="1"> \n <w id="w1.1">The</w> \n <w id="'
                        'w1.2">Hound</w> \n <w id="w1.3">of</w> \n <w id="w1.4">the'
                        '</w> \n <w id="w1.5">Baskervilles</w>   \n <w id="w1.6">by'
                        '</w> \n <w id="w1.7">Sir</w> \n <w id="w1.8">Arthur</w> \n '
                        '<w id="w1.9">Conan</w> \n <w id="w1.10">Doyle</w>   \n <w '
                        'id="w1.11">Aligned</w> \n <w id="w1.12">by</w>\n <w id="w1.'
                        '13">:</w> \n <w id="w1.14">András</w> \n <w id="w1.15">'
                        'Farkas</w> \n <w id="w1.16">(</w>\n <w id="w1.17">fully</w> '
                        '\n <w id="w1.18">reviewed</w>\n <w id="w1.19">)</w> \n</'
                        'meta></head><body>\n<s cld2="en" cld2conf="0.97" id="s1" '
                        'langid="en" langidconf="0.99">\n <chunk id="c1-1" type="NP'
                        '">\n  <w hun="NN" id="w1.1" lem="source" pos="NN" tree="NN'
                        '">Source&amp;&lt;&gt;"\'</w>\n </chunk>\n <w hun=":" '
                        'id="w1.2" lem=":" pos'
                        '=":" tree=":">:</w>\n <chunk id="c1-3" type="NP">\n  <w '
                        'hun="NNP" id="w1.3" pos="NNP" tree="NN">manybooks.'
                        'netAudiobook</w>\n  <w hun="JJ" id="w1.4" lem="available" '
                        'pos="NN" tree="JJ">available</w>\n </chunk>\n <chunk id="'
                        'c1-4" type="ADVP">\n  <w hun="RB" id="w1.5" lem="here" '
                        'pos="RB" tree="RB">here</w>\n </chunk>\n</s>\n\n\n\n<s '
                        'cld2="un" cld2conf="0.0" id="s4" langid="en" langidconf'
                        '="0.17">\n <chunk id="c4-1" type="NP">\n  <w hun="NNP" '
                        'id="w4.1" lem="Chapter" pos="NNP" tree="NP">Chapter</w>\n  '
                        '<w hun="CD" id="w4.2" lem="1" pos="CD" tree="CD">1</w>\n  '
                        '<w hun="NNP" id="w4.3" lem="Mr." pos="NNP" tree="NP">Mr.</'
                        'w>\n  <w hun="NNP" id="w4.4" lem="Sherlock" pos="NNP" tree'
                        '="NP">Sherlock</w>\n  <w hun="NNP" id="w4.5" lem="Holmes" '
                        'pos="NNP" tree="NP">Holmes</w>\n </chunk>\n</s><p id="p5'
                        '">\n<s cld2="en" cld2conf="0.99" id="s5.0" langid="en" '
                        'langidconf="1.0">\n <chunk id="c5.0-1" type="NP">\n  <w hun'
                        '="NNP" id="w5.0.1" lem="Mr." pos="NNP" tree="NP">Mr.</w>\n  '
                        '<w hun="NNP" id="w5.0.2" lem="Sherlock" pos="NNP" tree="NP">'
                        'Sherlock</w>\n  <w hun="NNP" id="w5.0.3" lem="Holmes" pos="'
                        'NNP" tree="NP">Holmes</w>\n</chunk>\n</s>\n\n\n<s cld2="un" '
                        'cld2conf="0.0" id="s8.1" langid="en" langidconf="0.17">\n '
                        '<chunk id="c8.1-1" type="NP">\n  <w hun="PRP" id="w8.1.1" '
                        'lem="I" pos="PRP" tree="PP">I</w>\n </chunk>\n <chunk id="c8'
                        '.1-2" type="VP">\n  <w hun="VBP" id="w8.1.2" lem="believe" '
                        'pos="VBP" tree="VVP">believe</w>\n </chunk>\n</s></p>\n\n<p '
                        'id="p167">\n<s cld2="un" cld2conf="0.0" id="s167.0" langid="'
                        'de" langidconf="0.47">\n <chunk id="c167.0-1" type="NP">\n  '
                        '<w hun="JJ" id="w167.0.1" lem="&quot;" pos="NN" tree="``">"</'
                        'w>\n  <w hun="NN" id="w167.0.2" lem="excellent" pos="NNP" '
                        'tree="JJ">Excellent</w>\n </chunk>\n <w hun="." id="w167.0.'
                        '3" lem="!" pos="." tree="SENT">!</w>\n</s>\n \n\n\n</p>\n '
                        '</body>\n</text>\n')

            with zipfile.ZipFile(os.path.join(self.tempdir1,
                                              'RF_v1_xml_en.zip'), 'w') as zf:
                zf.write(os.path.join(self.tempdir1, 'RF', 'xml', 'en',
                                      '1996.xml'), arcname='RF/xml/en/1996.xml')

            os.mkdir(os.path.join(self.tempdir1, 'RF', 'xml', 'sv'))
            with open(os.path.join(self.tempdir1, 'RF', 'xml', 'sv',
                                   '1996.xml'), 'w') as f:
                f.write('<?xml version=\'1.0\' encoding=\'utf-8\'?>\n<text'
                        '>\n <head>\n  <meta> The Hound of the Baskervilles \n by '
                        'Sir Arthur Conan Doyle \n Aligned by: András Farkas (fully '
                        'reviewed) \n </meta>\n </head>\n <body>\n<s cld2="en" '
                        'cld2conf="0.96" id="s1" langid="de" langidconf="0.66">\n '
                        '<w id="w1.1">Source</w>\n <w id="w1.2">:</w> \n <w id="w1.'
                        '3">Project</w> \n <w id="w1.4">Gutenberg</w>\n</s>\n\n<s '
                        'cld2="ia" cld2conf="0.95" id="s4" langid="et" langidconf'
                        '="0.42">\n <w id="w4.1">Herra</w> \n <w id="w4.2">Sherlock'
                        '</w> \n <w id="w4.3">Holmes</w>\n <w id="w4.4">.</w>\n</s'
                        '><p id="p5">\n<s cld2="fi" cld2conf="0.99" id="s5.0" langid'
                        '="fi" langidconf="1.0">\n <w id="w5.0.1">Herra</w> \n <w '
                        'id="w5.0.2">Sherlock</w> \n <w id="w5.0.3">Holmes</w>\n</'
                        's>\n   \n<s cld2="fi" cld2conf="0.97" id="s8.1" langid="fi" '
                        'langidconf="1.0">\n <w id="w8.1.1">Luulenpa</w> \n <w id="'
                        'w8.1.2">että</w> \n <w id="w8.1.3">sinulla</w> \n</s></p>\n'
                        '<p id="p167">\n<s cld2="un" cld2conf="0.0" id="s167.0" '
                        'langid="fi" langidconf="0.38">\n <w id="w167.0.1">"</w>\n '
                        '<w id="w167.0.2">Erinomaista</w>\n <w id="w167.0.3">.</w>\n'
                        '</s></p>\n </body>\n</text>\n')

            with zipfile.ZipFile(os.path.join(self.tempdir1,
                                              'RF_v1_xml_sv.zip'), 'w') as zf:
                zf.write(os.path.join(self.tempdir1, 'RF', 'xml', 'sv',
                                      '1996.xml'), arcname='RF/xml/sv/1996.xml')

            shutil.copyfile(os.path.join(self.tempdir1, 'RF_v1_xml_en.zip'),
                            os.path.join(self.tempdir1, 'en.zip'))
            shutil.copyfile(os.path.join(self.tempdir1, 'RF_v1_xml_sv.zip'),
                            os.path.join(self.tempdir1, 'sv.zip'))

            with open(os.path.join(self.tempdir1, 'books_alignment.xml'),
                      'w') as f:
                f.write('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE '
                        'cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                        '<cesAlign version="1.0">\n<linkGrp targType="s" fromDoc="en/'
                        '1996.xml.gz" '
                        'toDoc="sv/1996.xml.gz" '
                        '>\n<link xtargets="s1;s1" id="SL1"/>\n<link xtargets="s4;s4" '
                        'id="SL4"/>\n<link xtargets="s5.0;s5.0" id="SL5.0"/>\n<link '
                        'xtargets="s8.1;s8.1" id="SL8.1"/>\n<link xtargets="s167.0'
                        ';s167.0" id="SL167.0"/>\n  </linkGrp>\n</cesAlign>\n')

            with open(os.path.join(self.tempdir1, 'books_alignment_nonalpha.xml'),
                      'w') as f:
                f.write('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE '
                        'cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                        '<cesAlign version="1.0">\n<linkGrp targType="s" fromDoc="sv/'
                        '1996.xml.gz" '
                        'toDoc="en/1996.xml.gz" '
                        '>\n<link xtargets="s1;s1" id="SL1"/>\n<link xtargets="s4;s4" '
                        'id="SL4"/>\n<link xtargets="s5.0;s5.0" id="SL5.0"/>\n<link '
                        'xtargets="s8.1;s8.1" id="SL8.1"/>\n<link xtargets="s167.0'
                        ';s167.0" id="SL167.0"/>\n  </linkGrp>\n</cesAlign>\n')

            with gzip.open(os.path.join(self.tempdir1,
                                        'RF_v1_xml_en-sv.xml.gz'), 'wb') as f:
                with open(os.path.join(self.tempdir1, 'books_alignment.xml'),
                          'rb') as b:
                    f.write(b.read())

            with open(os.path.join(self.tempdir1, 'non_alignment.xml'),
                      'w') as f:
                f.write('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE '
                        'cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                        '<cesAlign version="1.0">\n<linkGrp targType="s" fromDoc="en/'
                        '1996.xml.gz" '
                        'toDoc="sv/1996.xml.gz" '
                        '>\n<link xtargets=";s1" id="SL1"/>\n<link xtargets="s4;" '
                        'id="SL4"/>\n<link xtargets="s5.0;s5.0" id="SL5.0"/>\n  '
                        '</linkGrp>\n</cesAlign>\n')

        if ('OPUS_TEST_SAVE' in os.environ.keys() and
            os.path.exists(os.path.join(os.environ['OPUS_TEST_SAVE'], OPUS_ROOT))):
            self.root_directory = os.path.join(os.environ['OPUS_TEST_SAVE'], OPUS_ROOT)
        else:
            self.root_directory = tempfile.mkdtemp()

            en_doc_text_xml = '''<?xml version="1.0" encoding="utf-8"?>
                <text> <p id="1"> <s id="s1.1">
                 <w id="w1.1">en_word1.1</w>
                 <w id="w1.2">en_word1.2</w>
                 <w id="w1.3">en_word1.3</w>
                 <w id="w1.4">en_word1.4</w>
                 <w id="w1.5">en_word1.5</w>
                </s><s id="s1.2">
                 <w id="w2.1">en_word2.1</w>
                 <w id="w2.2">en_word2.2</w>
                 <w id="w2.3">en_word2.3</w>
                 <w id="w2.4">en_word2.4</w>
                 <w id="w2.5">en_word2.5</w>
                </s><s id="s1.3">
                 <w id="w3.1">en_word3.1</w>
                 <w id="w3.2">en_word3.2</w>
                 <w id="w3.3">en_word3.3</w>
                 <w id="w3.4">en_word3.4</w>
                 <w id="w3.5">en_word3.5</w>
                </s><s id="s1.4">
                 <w id="w4.1">en_word4.1</w>
                 <w id="w4.2">en_word4.2</w>
                 <w id="w4.3">en_word4.3</w>
                 <w id="w4.4">en_word4.4</w>
                 <w id="w4.5">en_word4.5</w>
                </s><s id="s1.5">
                 <w id="w5.1">en_word5.1</w>
                 <w id="w5.2">en_word5.2</w>
                 <w id="w5.3">en_word5.3</w>
                 <w id="w5.4">en_word5.4</w>
                 <w id="w5.5">en_word5.5</w>
                </s></p></text>
                '''
            en_doc_text_raw = '''<?xml version="1.0" encoding="utf-8"?>
                <text> <p id="1">
                <s id="s1.1">en_word1.1 en_word1.2 en_word1.3 en_word1.4 en_word1.5</s>
                <s id="s1.2">en_word2.1 en_word2.2 en_word2.3 en_word2.4 en_word2.5</s>
                <s id="s1.3">en_word3.1 en_word3.2 en_word3.3 en_word3.4 en_word3.5</s>
                <s id="s1.4">en_word4.1 en_word4.2 en_word4.3 en_word4.4 en_word4.5</s>
                <s id="s1.5">en_word5.1 en_word5.2 en_word5.3 en_word5.4 en_word5.5</s>
                </p></text>
                '''

            os.makedirs(os.path.join(self.root_directory, 'TEST', 'latest', 'xml', 'en'))
            os.makedirs(os.path.join(self.root_directory, 'TEST', 'latest', 'xml', 'fr'))
            os.makedirs(os.path.join(self.root_directory, 'TEST', 'latest', 'raw', 'en'))
            os.makedirs(os.path.join(self.root_directory, 'TEST', 'latest', 'raw', 'fr'))

            for i in range(3):
                with open(os.path.join(self.root_directory, 'TEST', 'latest', 'xml', 'en',
                                       f'doc_{i+1}.xml'), 'w') as f:
                    f.write(en_doc_text_xml.replace('en_word', 'e'))
                with open(os.path.join(self.root_directory, 'TEST', 'latest', 'xml', 'fr',
                                       f'doc_{i+1}.xml'), 'w') as f:
                    f.write(en_doc_text_xml.replace('en_word', 'f'))
                with open(os.path.join(self.root_directory, 'TEST', 'latest', 'raw', 'en',
                                       f'doc_{i+1}.xml'), 'w') as f:
                    f.write(en_doc_text_raw.replace('en_word', 'e'))
                with open(os.path.join(self.root_directory, 'TEST', 'latest', 'raw', 'fr',
                                       f'doc_{i+1}.xml'), 'w') as f:
                    f.write(en_doc_text_raw.replace('en_word', 'f'))

            with zipfile.ZipFile(os.path.join(self.root_directory,
                                              'TEST', 'latest', 'xml', 'en.zip'), 'w') as zf:
                for i in range(3):
                    zf.write(os.path.join(self.root_directory, 'TEST', 'latest', 'xml', 'en',
                                      f'doc_{i+1}.xml'), arcname=f'TEST/xml/en/doc_{i+1}.xml')
            with zipfile.ZipFile(os.path.join(self.root_directory,
                                              'TEST', 'latest', 'xml', 'fr.zip'), 'w') as zf:
                for i in range(3):
                    zf.write(os.path.join(self.root_directory, 'TEST', 'latest', 'xml', 'fr',
                                      f'doc_{i+1}.xml'), arcname=f'TEST/xml/fr/doc_{i+1}.xml')
            with zipfile.ZipFile(os.path.join(self.root_directory,
                                              'TEST', 'latest', 'raw', 'en.zip'), 'w') as zf:
                for i in range(3):
                    zf.write(os.path.join(self.root_directory, 'TEST', 'latest', 'raw', 'en',
                                      f'doc_{i+1}.xml'), arcname=f'TEST/raw/en/doc_{i+1}.xml')
            with zipfile.ZipFile(os.path.join(self.root_directory,
                                              'TEST', 'latest', 'raw', 'fr.zip'), 'w') as zf:
                for i in range(3):
                    zf.write(os.path.join(self.root_directory, 'TEST', 'latest', 'raw', 'fr',
                                      f'doc_{i+1}.xml'), arcname=f'TEST/raw/fr/doc_{i+1}.xml')

            with open(os.path.join(self.root_directory, 'TEST', 'latest', 'xml', 'en-fr.xml'),
                      'w') as f:
                f.write('''<?xml version="1.0" encoding="utf-8"?>
                    <!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">
                    <cesAlign version="1.0">
                    <linkGrp targType="s" fromDoc="en/doc_1.xml.gz" toDoc="fr/doc_1.xml.gz">
                    <link xtargets="s1.1;s1.1" id="SL1" />
                    <link xtargets="s1.2;s1.2" id="SL2" />
                    <link xtargets="s1.4;s1.4" id="SL3" />
                    </linkGrp>
                    <linkGrp targType="s" fromDoc="en/doc_2.xml.gz" toDoc="fr/doc_2.xml.gz">
                    <link xtargets="s1.2;s1.2 s1.3" id="SL1" />
                    <link xtargets="s1.4 s1.5;s1.4" id="SL2" />
                    </linkGrp>
                    <linkGrp targType="s" fromDoc="en/doc_3.xml.gz" toDoc="fr/doc_3.xml.gz">
                    <link xtargets="s1.1 s1.2;s1.2" id="SL1" />
                    <link xtargets="s1.3;s1.3" id="SL2" />
                    </linkGrp>
                    </cesAlign>
                    ''')

            with gzip.open(os.path.join(self.root_directory, 'TEST', 'latest', 'xml', 'en-fr.xml.gz'), 'wb') as f:
                with open(os.path.join(self.root_directory,  'TEST', 'latest', 'xml', 'en-fr.xml'), 'rb') as b:
                    f.write(b.read())

            os.makedirs(os.path.join(self.root_directory, 'RF', 'latest',
                                     'xml'))

            with gzip.open(os.path.join(self.root_directory, 'RF', 'latest',
                                        'xml', 'fi-sv.xml.gz'), 'wb') as f:
                with open(os.path.join(self.tempdir1, 'books_alignment.xml'),
                          'rb') as b:
                    f.write(b.read())

            with gzip.open(os.path.join(self.root_directory, 'RF', 'latest',
                                        'xml', 'ab-cd.xml.gz'), 'wb') as f:
                with open(os.path.join(self.tempdir1, 'books_alignment.xml'),
                          'rb') as b:
                    f.write(b.read())

            add_to_root_dir(corpus='RF', source='en', target='sv',
                            preprocess='xml', root_dir=self.root_directory)

            add_to_root_dir(corpus='RF', source='en', target='es',
                            preprocess='xml', root_dir=self.root_directory)

            os.mkdir(os.path.join(self.root_directory, 'RF', 'latest', 'raw'))

            add_to_root_dir(corpus='RF', source='en', target='sv',
                            preprocess='raw', root_dir=self.root_directory)

            os.mkdir(os.path.join(self.root_directory, 'RF', 'latest',
                                  'parsed'))

            add_to_root_dir(corpus='RF', source='en', target='sv',
                            preprocess='parsed', root_dir=self.root_directory)

            os.makedirs(os.path.join(self.root_directory, 'RF', 'v1', 'xml'))

            add_to_root_dir(corpus='RF', source='en', target='sv',
                            version='v1', preprocess='xml', root_dir=self.root_directory)

            add_to_root_dir(corpus='RF', source='en', target='es',
                            version='v1', preprocess='xml', root_dir=self.root_directory)

            os.makedirs(os.path.join(self.root_directory, 'OpenSubtitles',
                                     'v2018', 'raw'))
            os.makedirs(os.path.join(self.root_directory, 'OpenSubtitles',
                                     'v2018', 'xml'))

            add_to_root_dir(corpus='OpenSubtitles', source='eo', target='tl',
                            version='v2018', preprocess='raw', root_dir=self.root_directory)

            add_to_root_dir(corpus='OpenSubtitles', source='eo', target='tl',
                            version='v2018', preprocess='xml', root_dir=self.root_directory)

            os.makedirs(os.path.join(self.root_directory, 'Books',
                                     'latest', 'xml'))

            add_to_root_dir(corpus='Books', source='eo', target='pt',
                            preprocess='xml', root_dir=self.root_directory)

            add_to_root_dir(corpus='RF', source='fr', target='sv',
                            preprocess='xml', root_dir=self.root_directory)

            os.remove(os.path.join(self.root_directory, 'RF', 'latest', 'xml',
                                   'fr.zip'))

        self.opr = OpusRead(directory='RF', source='en', target='sv',
                            root_directory=self.root_directory)

        self.maxDiff= None

    @classmethod
    def tearDownClass(self):
        if 'OPUS_TEST_SAVE' in os.environ.keys():
            save_path = os.environ['OPUS_TEST_SAVE']
            if not os.path.exists(os.path.join(save_path, OPUS_TEMP)):
                shutil.copytree(self.tempdir1, os.path.join(save_path, OPUS_TEMP))
            if not os.path.exists(os.path.join(save_path, OPUS_ROOT)):
                shutil.copytree(self.root_directory, os.path.join(save_path, OPUS_ROOT))
        else:
            shutil.rmtree(self.tempdir1)
            shutil.rmtree(self.root_directory)

    def tearDown(self):
        pass

    def test_normal_xml_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=2,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(f.read(),
                             '\n# en/1988.xml.gz\n'
                             '# sv/1988.xml.gz\n\n'
                             '================================\n(src)="s1.1">State'
                             'ment of Government Policy by the Prime Minister , Mr'
                             ' Ingvar Carlsson , at the Opening of the Swedish Parl'
                             'iament on Tuesday , 4 October , 1988 .\n(trg)="s1.1"'
                             '>REGERINGSFÖRKLARING .\n============================'
                             '====\n(src)="s2.1">Your Majesties , Your Royal Highn'
                             'esses , Mr Speaker , Members of the Swedish Parliame'
                             'nt .\n(trg)="s2.1">Eders Majestäter , Eders Kungliga'
                             ' Högheter , herr talman , ledamöter av Sveriges riks'
                             'dag !\n================================\n')

    def test_normal_xml_write_link_end_and_linkGrp_end_on_same_line(self):
        same_line = os.path.join(self.tempdir1, 'test_files', 'sameline')
        with open(same_line, 'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                '<cesAlign version="1.0">\n'
                ' <linkGrp targType="s" toDoc="sv/1988.xml.gz" fromDoc="en/1988.xml.gz">\n'
                '<link certainty="1.08657" xtargets="s72.1;s72.1" id="SL151" /></linkGrp>\n'
                ' <linkGrp targType="s" toDoc="sv/1996.xml.gz" fromDoc="en/1996.xml.gz">\n'
                '<link certainty="0.530172" xtargets="s60.1;s57.1" id="SL68" /></linkGrp>\n'
                '</cesAlign>\n')

        OpusRead(directory='RF', source='en', target='sv',
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 root_directory=self.root_directory,
                 alignment_file=same_line).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '\n# en/1988.xml.gz\n'
                '# sv/1988.xml.gz\n'
                '\n================================\n'
                '(src)="s72.1">It is the Government \'s resposibility '
                'and aim to put to use all good initiatives , to work '
                'for broad solutions and to pursue a policy in the '
                'interests of the whole nation .\n'
                '(trg)="s72.1">Det är regeringens ansvar och strävan att '
                'ta till vara alla goda initiativ , att verka för breda '
                'lösningar och att föra en politik i hela folkets intresse .\n'
                '================================\n'
                '\n# en/1996.xml.gz\n'
                '# sv/1996.xml.gz\n'
                '\n================================\n'
                '(src)="s60.1">This will ensure the cohesion of Swedish society .\n'
                '(trg)="s57.1">Så kan vi hålla samman Sverige .\n'
                '================================\n')

    def test_every_nth_alignment(self):
        same_line = os.path.join(self.tempdir1, 'test_files', 'sameline')
        with open(same_line, 'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<cesAlign version="1.0">\n'
                ' <linkGrp targType="s" toDoc="sv/1988.xml.gz" fromDoc="en/1988.xml.gz">\n'
                '  <link xtargets="s72.1;s72.1" />\n'
                ' </linkGrp>\n'
                ' <linkGrp targType="s" toDoc="sv/1996.xml.gz" fromDoc="en/1996.xml.gz">\n'
                '  <link xtargets="s60.1;s57.1" />\n'
                ' </linkGrp>\n'
                '</cesAlign>\n')

        output = pairPrinterToVariable(
            directory='RF', source='en', target='sv', maximum=1,
            every_n=2, root_directory=self.root_directory,
            alignment_file=same_line)
        self.assertIn('(src)="s60.1"', output)
        self.assertNotIn('(src)="s72.1"', output)

    def test_normal_xml_write_verbose(self):
        with mock.patch('sys.stderr', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write=[os.path.join(
                         self.tempdir1, 'test_files', 'test_result')],
                     root_directory=self.root_directory, verbose=True).printPairs()
            alignment=os.path.join(self.root_directory, 'RF', 'latest', 'xml', 'en-sv.xml.gz')
            var = output.getvalue()
            self.assertIn('Parsing file "{}'.format(alignment), var)
            self.assertIn('Parsing file "RF/xml/en/1988.xml"', var)
            self.assertIn('Parsing file "RF/xml/sv/1988.xml"', var)

    def test_normal_xml_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1988.xml.gz\n'
                '# sv/1988.xml.gz\n\n'
                '================================\n(src)="s1.1">State'
                'ment of Government Policy by the Prime Minister , Mr'
                ' Ingvar Carlsson , at the Opening of the Swedish Parl'
                'iament on Tuesday , 4 October , 1988 .\n(trg)="s1.1"'
                '>REGERINGSFÖRKLARING .\n============================'
                '====\n', var)

    def test_normal_xml_print_verbose(self):
        with mock.patch('sys.stderr', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, root_directory=self.root_directory, verbose=True).printPairs()
            var = output.getvalue()
            self.assertIn('Parsing file "'+self.root_directory+'/RF/latest/xml/en-sv.xml.gz"', var)
            self.assertIn('Parsing file "RF/xml/en/1988.xml"', var)
            self.assertIn('Parsing file "RF/xml/sv/1988.xml"', var)

    def test_normal_raw_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 preprocess='raw', root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '\n# en/1988.xml.gz\n'
                '# sv/1988.xml.gz\n\n'
                '================================\n(src)="s1.1">State'
                'ment of Government Policy by the Prime Minister, Mr'
                ' Ingvar Carlsson, at the Opening of the Swedish Parl'
                'iament on Tuesday, 4 October, 1988.\n(trg)="s1.1"'
                '>REGERINGSFÖRKLARING.\n============================'
                '====\n')

    def test_normal_raw_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, preprocess='raw', root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1988.xml.gz\n'
                '# sv/1988.xml.gz\n\n'
                '================================\n(src)="s1.1">State'
                'ment of Government Policy by the Prime Minister, Mr'
                ' Ingvar Carlsson, at the Opening of the Swedish Parl'
                'iament on Tuesday, 4 October, 1988.\n(trg)="s1.1"'
                '>REGERINGSFÖRKLARING.\n============================'
                '====\n', var)

    def test_normal_raw_print_OpenSubtitles(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='OpenSubtitles', source='eo', release='v2018',
                     target='tl', maximum=1, preprocess='raw',
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# eo/2009/1187043/6483790.xml.gz\n'
                '# tl/2009/1187043/6934998.xml.gz\n\n'
                '================================\n'
                '(src)="1">Ĉiuj nomoj, roluloj kaj eventoj reprezentitaj en ĉi '
                'tiu filmo estas fikciaj.\n'
                '================================\n', var)

    def test_normal_parsed_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 preprocess='parsed', print_annotations=True,
                 source_annotations=['upos', 'feats', 'lemma'],
                 target_annotations=['upos', 'feats', 'lemma'],
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '\n# en/1988.xml.gz\n# sv/1988.xml.gz\n\n'
                '================================'
                '\n(src)="s1.1">Statement|NOUN|Number=Sing|statement '
                'of|ADP|of Government|NOUN|Number=Sing|government Pol'
                'icy|NOUN|Number=Sing|policy by|ADP|by the|DET|Defini'
                'te=Def|PronType=Art|the Prime|PROPN|Number=Sing|Prim'
                'e Minister|PROPN|Number=Sing|Minister ,|PUNCT|, Mr|P'
                'ROPN|Number=Sing|Mr Ingvar|PROPN|Number=Sing|Ingvar '
                'Carlsson|PROPN|Number=Sing|Carlsson ,|PUNCT|, at|ADP'
                '|at the|DET|Definite=Def|PronType=Art|the Opening|NO'
                'UN|Number=Sing|opening of|ADP|of the|DET|Definite=De'
                'f|PronType=Art|the Swedish|ADJ|Degree=Pos|swedish Pa'
                'rliament|NOUN|Number=Sing|parliament on|ADP|on Tuesd'
                'ay|PROPN|Number=Sing|Tuesday ,|PUNCT|, 4|NUM|NumType'
                '=Card|4 October|PROPN|Number=Sing|October ,|PUNCT|, '
                '1988|NUM|NumType=Card|1988 .|PUNCT|.\n(trg)="s1.1">R'
                'EGERINGSFÖRKLARING|NOUN|Case=Nom|Definite=Ind|Gender'
                '=Neut|Number=Sing|Regeringsförklaring .|PUNCT|.'
                '\n================================\n')

    def test_normal_parsed_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, preprocess='parsed', print_annotations=True,
                     source_annotations=['upos', 'feats', 'lemma'],
                     target_annotations=['upos', 'feats', 'lemma'],
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1988.xml.gz\n# sv/1988.xml.gz\n\n'
                '================================'
                '\n(src)="s1.1">Statement|NOUN|Number=Sing|statement '
                'of|ADP|of Government|NOUN|Number=Sing|government Pol'
                'icy|NOUN|Number=Sing|policy by|ADP|by the|DET|Defini'
                'te=Def|PronType=Art|the Prime|PROPN|Number=Sing|Prim'
                'e Minister|PROPN|Number=Sing|Minister ,|PUNCT|, Mr|P'
                'ROPN|Number=Sing|Mr Ingvar|PROPN|Number=Sing|Ingvar '
                'Carlsson|PROPN|Number=Sing|Carlsson ,|PUNCT|, at|ADP'
                '|at the|DET|Definite=Def|PronType=Art|the Opening|NO'
                'UN|Number=Sing|opening of|ADP|of the|DET|Definite=De'
                'f|PronType=Art|the Swedish|ADJ|Degree=Pos|swedish Pa'
                'rliament|NOUN|Number=Sing|parliament on|ADP|on Tuesd'
                'ay|PROPN|Number=Sing|Tuesday ,|PUNCT|, 4|NUM|NumType'
                '=Card|4 October|PROPN|Number=Sing|October ,|PUNCT|, '
                '1988|NUM|NumType=Card|1988 .|PUNCT|.\n(trg)="s1.1">R'
                'EGERINGSFÖRKLARING|NOUN|Case=Nom|Definite=Ind|Gender'
                '=Neut|Number=Sing|Regeringsförklaring .|PUNCT|.'
                '\n================================\n', var)

    def test_normal_parsed_print_unalphabetical(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='sv', target='en',
                     maximum=1, preprocess='parsed', print_annotations=True,
                     source_annotations=['upos', 'feats', 'lemma'],
                     target_annotations=['upos', 'feats', 'lemma'],
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1988.xml.gz\n# sv/1988.xml.gz\n\n'
                '================================'
                '\n(src)="s1.1">REGERINGSFÖRKLARING|NOUN|Case=Nom|Definit'
                'e=Ind|Gender=Neut|Number=Sing|Regeringsförklaring .|PUNC'
                'T|.\n(trg)="s1.1">Statement|NOUN|Number=Sing|statement '
                'of|ADP|of Government|NOUN|Number=Sing|government Pol'
                'icy|NOUN|Number=Sing|policy by|ADP|by the|DET|Defini'
                'te=Def|PronType=Art|the Prime|PROPN|Number=Sing|Prim'
                'e Minister|PROPN|Number=Sing|Minister ,|PUNCT|, Mr|P'
                'ROPN|Number=Sing|Mr Ingvar|PROPN|Number=Sing|Ingvar '
                'Carlsson|PROPN|Number=Sing|Carlsson ,|PUNCT|, at|ADP'
                '|at the|DET|Definite=Def|PronType=Art|the Opening|NO'
                'UN|Number=Sing|opening of|ADP|of the|DET|Definite=De'
                'f|PronType=Art|the Swedish|ADJ|Degree=Pos|swedish Pa'
                'rliament|NOUN|Number=Sing|parliament on|ADP|on Tuesd'
                'ay|PROPN|Number=Sing|Tuesday ,|PUNCT|, 4|NUM|NumType'
                '=Card|4 October|PROPN|Number=Sing|October ,|PUNCT|, '
                '1988|NUM|NumType=Card|1988 .|PUNCT|.'
                '\n================================\n', var)

    def test_normal_parsed_print_all_attributes(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, preprocess='parsed', print_annotations=True,
                     source_annotations=['all_attrs'], target_annotations=['all_attrs'],
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1988.xml.gz\n# sv/1988.xml.gz\n\n'
                '================================'
                '\n(src)="s1.1">Statement|root|Number=Sing|0|w1.1.1|state'
                'ment|NOUN|NOUN of|case|w1.1.4|w1.1.2|of|ADP|ADP Governme'
                'nt|compound|Number=Sing|w1.1.4|w1.1.3|government|NOUN|NO'
                'UN Policy|nmod|Number=Sing|w1.1.1|w1.1.4|policy|NOUN|NOU'
                'N by|case|w1.1.8|w1.1.5|by|ADP|ADP the|det|Definite=Def|'
                'PronType=Art|w1.1.8|w1.1.6|the|DET|DET Prime|compound|Nu'
                'mber=Sing|w1.1.8|w1.1.7|Prime|PROPN|PROPN Minister|nmod|'
                'Number=Sing|w1.1.1|w1.1.8|Minister|SpaceAfter=No|PROPN|P'
                'ROPN ,|punct|w1.1.8|w1.1.9|,|PUNCT|PUNCT Mr|compound|Num'
                'ber=Sing|w1.1.12|w1.1.10|Mr|PROPN|PROPN Ingvar|flat|Numb'
                'er=Sing|w1.1.10|w1.1.11|Ingvar|PROPN|PROPN Carlsson|flat'
                '|Number=Sing|w1.1.8|w1.1.12|Carlsson|SpaceAfter=No|PROPN'
                '|PROPN ,|punct|w1.1.1|w1.1.13|,|PUNCT|PUNCT at|case|w1.1'
                '.16|w1.1.14|at|ADP|ADP the|det|Definite=Def|PronType=Art'
                '|w1.1.16|w1.1.15|the|DET|DET Opening|nmod|Number=Sing|w1'
                '.1.1|w1.1.16|opening|NOUN|NOUN of|case|w1.1.20|w1.1.17|o'
                'f|ADP|ADP the|det|Definite=Def|PronType=Art|w1.1.20|w1.1'
                '.18|the|DET|DET Swedish|amod|Degree=Pos|w1.1.20|w1.1.19|'
                'swedish|ADJ|ADJ Parliament|nmod|Number=Sing|w1.1.16|w1.1'
                '.20|parliament|NOUN|NOUN on|case|w1.1.22|w1.1.21|on|ADP|'
                'ADP Tuesday|nmod|Number=Sing|w1.1.16|w1.1.22|Tuesday|Spa'
                'ceAfter=No|PROPN|PROPN ,|punct|w1.1.1|w1.1.23|,|PUNCT|PU'
                'NCT 4|nummod|NumType=Card|w1.1.25|w1.1.24|4|NUM|NUM Octo'
                'ber|appos|Number=Sing|w1.1.1|w1.1.25|October|SpaceAfter='
                'No|PROPN|PROPN ,|punct|w1.1.25|w1.1.26|,|PUNCT|PUNCT 198'
                '8|nummod|NumType=Card|w1.1.25|w1.1.27|1988|SpaceAfter=No'
                '|NUM|NUM .|punct|w1.1.1|w1.1.28|.|SpaceAfter=No|PUNCT|PU'
                'NCT\n(trg)="s1.1">REGERINGSFÖRKLARING|root|Case=Nom|Defini'
                'te=Ind|Gender=Neut|Number=Sing|0|w1.1.1|Regeringsförklar'
                'ing|SpaceAfter=No|NOUN|NOUN .|punct|w1.1.1|w1.1.2|.|Spac'
                'eAfter=No|PUNCT|PUNCT'
                '\n================================\n', var)

    def test_tmx_xml_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 write_mode='tmx', root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '<?xml version="1.0" encoding="utf-8"?>\n<tmx version="1.4.">'
                '\n<header srclang="en"\n\tadminlang="en"\n\tsegtype='
                '"sentence"\n\tdatatype="PlainText" />\n\t<body>\n\t\t<tu>'
                '\n\t\t\t<tuv xml:lang="en"><seg>Statement of Governm'
                'ent Policy by the Prime Minister , Mr Ingvar Carlsso'
                'n , at the Opening of the Swedish Parliament on Tues'
                'day , 4 October , 1988 .'
                '</seg></tuv>\n\t\t\t<tuv xml:lang="sv"><seg>REGERING'
                'SFÖRKLARING .</seg></tuv>\n\t\t</tu>\n\t</body>\n</tmx>\n')

    def test_tmx_xml_write_unalphabetical(self):
        OpusRead(directory='RF', source='sv', target='en', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 write_mode='tmx', root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '<?xml version="1.0" encoding="utf-8"?>\n<tmx version="1.4.">'
                '\n<header srclang="sv"\n\tadminlang="en"\n\tsegtype='
                '"sentence"\n\tdatatype="PlainText" />\n\t<body>\n\t\t<tu>'
                '\n\t\t\t<tuv xml:lang="sv"><seg>REGERING'
                'SFÖRKLARING .</seg></tuv>\n\t\t\t<tuv xml:lang="en">'
                '<seg>Statement of Governm'
                'ent Policy by the Prime Minister , Mr Ingvar Carlsso'
                'n , at the Opening of the Swedish Parliament on Tues'
                'day , 4 October , 1988 .'
                '</seg></tuv>\n\t\t</tu>\n\t</body>\n</tmx>\n')

    def test_tmx_xml_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write_mode='tmx', root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '<?xml version="1.0" encoding="utf-8"?>\n<tmx version="1.4.">'
                '\n<header srclang="en"\n\tadminlang="en"\n\tsegtype='
                '"sentence"\n\tdatatype="PlainText" />\n\t<body>', var)
            self.assertIn(
                '<tu>'
                '\n\t\t\t<tuv xml:lang="en"><seg>Statement of Governm'
                'ent Policy by the Prime Minister , Mr Ingvar Carlsso'
                'n , at the Opening of the Swedish Parliament on Tues'
                'day , 4 October , 1988 .'
                '</seg></tuv>\n\t\t\t<tuv xml:lang="sv"><seg>REGERING'
                'SFÖRKLARING .</seg></tuv>\n\t\t</tu>\n\t</body>\n</tmx>\n', var)

    def test_tmx_xml_print_verbose(self):
        with mock.patch('sys.stderr', new=io.StringIO()) as output:
            var = pairPrinterToVariable(
                directory='RF', source='en', target='sv',
                maximum=1, write_mode='tmx', root_directory=self.root_directory,
                verbose=True)
            var = output.getvalue()
            self.assertIn('Parsing file "'+self.root_directory+'/RF/latest/xml/en-sv.xml.gz"', var)
            self.assertIn('Parsing file "RF/xml/en/1988.xml"', var)
            self.assertIn('Parsing file "RF/xml/sv/1988.xml"', var)

    def test_tmx_xml_print_unalphabetical(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='sv', target='en',
                     maximum=1, write_mode='tmx', root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '<?xml version="1.0" encoding="utf-8"?>\n<tmx version="1.4.">'
                '\n<header srclang="sv"\n\tadminlang="en"\n\tsegtype='
                '"sentence"\n\tdatatype="PlainText" />\n\t<body>\n\t\t<tu>'
                '\n\t\t\t<tuv xml:lang="sv"><seg>REGERING'
                'SFÖRKLARING .</seg></tuv>\n\t\t\t<tuv xml:lang="en"><seg'
                '>Statement of Governm'
                'ent Policy by the Prime Minister , Mr Ingvar Carlsso'
                'n , at the Opening of the Swedish Parliament on Tues'
                'day , 4 October , 1988 .'
                '</seg></tuv>\n\t\t</tu>\n\t</body>\n</tmx>\n', var)

    def test_tmx_raw_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write_mode='tmx',
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 preprocess='raw', root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '<?xml version="1.0" encoding="utf-8"?>\n<tmx version="1.4.">'
                '\n<header srclang="en"\n\tadminlang="en"\n\tsegtype='
                '"sentence"\n\tdatatype="PlainText" />\n\t<body>\n\t\t<tu>'
                '\n\t\t\t<tuv xml:lang="en"><seg>Statement of Governm'
                'ent Policy by the Prime Minister, Mr Ingvar Carlsso'
                'n, at the Opening of the Swedish Parliament on Tues'
                'day, 4 October, 1988.'
                '</seg></tuv>\n\t\t\t<tuv xml:lang="sv"><seg>REGERING'
                'SFÖRKLARING.</seg></tuv>\n\t\t</tu>\n\t</body>\n</tmx>\n')

    def test_tmx_raw_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write_mode='tmx', preprocess='raw',
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '<?xml version="1.0" encoding="utf-8"?>\n<tmx version="1.4.">'
                '\n<header srclang="en"\n\tadminlang="en"\n\tsegtype='
                '"sentence"\n\tdatatype="PlainText" />\n\t<body>', var)
            self.assertIn(
                '<tuv xml:lang="en"><seg>Statement of Governm'
                'ent Policy by the Prime Minister, Mr Ingvar Carlsso'
                'n, at the Opening of the Swedish Parliament on Tues'
                'day, 4 October, 1988.'
                '</seg></tuv>\n\t\t\t<tuv xml:lang="sv"><seg>REGERING'
                'SFÖRKLARING.</seg></tuv>\n\t\t</tu>\n\t</body>\n</tmx>\n', var)

    def test_tmx_parsed_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 write_mode='tmx', preprocess='parsed', print_annotations=True,
                 source_annotations=['upos', 'feats', 'lemma'],
                 target_annotations=['upos', 'feats', 'lemma'],
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '<?xml version="1.0" encoding="utf-8"?>\n<tmx version="1.4.">'
                '\n<header srclang="en"\n\tadminlang="en"\n\tsegtype='
                '"sentence"\n\tdatatype="PlainText" />\n\t<body>\n\t\t<tu>'
                '\n\t\t\t<tuv xml:lang="en"><seg>Statement|NOUN|Numbe'
                'r=Sing|statement of|ADP|of Government|NOUN|Number=Si'
                'ng|government Policy|NOUN|Number=Sing|policy by|ADP|'
                'by the|DET|Definite=Def|PronType=Art|the Prime|PROPN'
                '|Number=Sing|Prime Minister|PROPN|Number=Sing|Minist'
                'er ,|PUNCT|, Mr|PROPN|Number=Sing|Mr Ingvar|PROPN|Nu'
                'mber=Sing|Ingvar Carlsson|PROPN|Number=Sing|Carlsson '
                ',|PUNCT|, at|ADP|at the|DET|Definite=Def|PronType=Ar'
                't|the Opening|NOUN|Number=Sing|opening of|ADP|of the'
                '|DET|Definite=Def|PronType=Art|the Swedish|ADJ|Degre'
                'e=Pos|swedish Parliament|NOUN|Number=Sing|parliament '
                'on|ADP|on Tuesday|PROPN|Number=Sing|Tuesday ,|PUNCT|'
                ', 4|NUM|NumType=Card|4 October|PROPN|Number=Sing|Oct'
                'ober ,|PUNCT|, 1988|NUM|NumType=Card|1988 .|PUNCT|.<'
                '/seg></tuv>\n\t\t\t<tuv xml:lang="sv"><seg>REGERINGS'
                'FÖRKLARING|NOUN|Case=Nom|Definite=Ind|Gender=Neut|Nu'
                'mber=Sing|Regeringsförklaring .|PUNCT|.</seg></tuv>'
                '\n\t\t</tu>\n\t</body>\n</tmx>\n')

    def test_tmx_parsed_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write_mode='tmx', preprocess='parsed',
                     print_annotations=True,
                     source_annotations=['upos', 'feats', 'lemma'],
                     target_annotations=['upos', 'feats', 'lemma'],
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '<?xml version="1.0" encoding="utf-8"?>\n<tmx version="1.4.">'
                '\n<header srclang="en"\n\tadminlang="en"\n\tsegtype='
                '"sentence"\n\tdatatype="PlainText" />\n\t<body>', var)
            self.assertIn(
                '<tu>'
                '\n\t\t\t<tuv xml:lang="en"><seg>Statement|NOUN|Numbe'
                'r=Sing|statement of|ADP|of Government|NOUN|Number=Si'
                'ng|government Policy|NOUN|Number=Sing|policy by|ADP|'
                'by the|DET|Definite=Def|PronType=Art|the Prime|PROPN'
                '|Number=Sing|Prime Minister|PROPN|Number=Sing|Minist'
                'er ,|PUNCT|, Mr|PROPN|Number=Sing|Mr Ingvar|PROPN|Nu'
                'mber=Sing|Ingvar Carlsson|PROPN|Number=Sing|Carlsson '
                ',|PUNCT|, at|ADP|at the|DET|Definite=Def|PronType=Ar'
                't|the Opening|NOUN|Number=Sing|opening of|ADP|of the'
                '|DET|Definite=Def|PronType=Art|the Swedish|ADJ|Degre'
                'e=Pos|swedish Parliament|NOUN|Number=Sing|parliament '
                'on|ADP|on Tuesday|PROPN|Number=Sing|Tuesday ,|PUNCT|'
                ', 4|NUM|NumType=Card|4 October|PROPN|Number=Sing|Oct'
                'ober ,|PUNCT|, 1988|NUM|NumType=Card|1988 .|PUNCT|.<'
                '/seg></tuv>\n\t\t\t<tuv xml:lang="sv"><seg>REGERINGS'
                'FÖRKLARING|NOUN|Case=Nom|Definite=Ind|Gender=Neut|Nu'
                'mber=Sing|Regeringsförklaring .|PUNCT|.</seg></tuv>'
                '\n\t\t</tu>\n\t</body>\n</tmx>\n', var)

    def test_moses_xml_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src'),
                        os.path.join(self.tempdir1, 'test_files', 'test.trg')],
                 write_mode='moses', root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(f.read(),
                             'Statement of Government Policy by the Prime Minister , '
                             'Mr Ingvar Carlsson , at the Opening of the Swedish Parli'
                             'ament on Tuesday , 4 October , 1988 .\n')
        with open(os.path.join(self.tempdir1, 'test_files', 'test.trg'),
                  'r') as f:
            self.assertEqual(f.read(), 'REGERINGSFÖRKLARING .\n')

    def test_moses_xml_write_unalphabetical(self):
        OpusRead(directory='RF', source='sv', target='en', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src'),
                        os.path.join(self.tempdir1, 'test_files', 'test.trg')],
                 write_mode='moses', root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test.trg'),
                  'r') as f:
            self.assertEqual(f.read(),
                             'Statement of Government Policy by the Prime Minister , '
                             'Mr Ingvar Carlsson , at the Opening of the Swedish Parli'
                             'ament on Tuesday , 4 October , 1988 .\n')
        with open(os.path.join(self.tempdir1, 'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(f.read(), 'REGERINGSFÖRKLARING .\n')

    def test_moses_xml_write_with_file_names(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src'),
                        os.path.join(self.tempdir1, 'test_files', 'test.trg')],
                 write_mode='moses', print_file_names=True,
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(f.read(),
                             '\n<fromDoc>en/1988.xml.gz</fromDoc>\n\nStatement of Gover'
                             'nment Policy by the Prime Minister , '
                             'Mr Ingvar Carlsson , at the Opening of the Swedish Parli'
                             'ament on Tuesday , 4 October , 1988 .\n')
        with open(os.path.join(self.tempdir1, 'test_files', 'test.trg'),
                  'r') as f:
            self.assertEqual(f.read(),
                             '\n<toDoc>sv/1988.xml.gz</toDoc>\n\nREGERINGSFÖRKLARING .\n')

    def test_moses_xml_write_single_file(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src')],
                 write_mode='moses', root_directory=self.root_directory
                 ).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(f.read(),
                             'Statement of Government Policy by the Prime Minister , '
                             'Mr Ingvar Carlsson , at the Opening of the Swedish Parli'
                             'ament on Tuesday , 4 October , 1988 .\tREGERINGSFÖRK'
                             'LARING .\n')

    def test_moses_xml_write_single_file_unalphabetical(self):
        OpusRead(directory='RF', source='sv', target='en', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src')],
                 write_mode='moses', root_directory=self.root_directory
                 ).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(f.read(),
                             'REGERINGSFÖRKLARING .\tStatement of Government Poli'
                             'cy by the Prime Minister , Mr Ingvar Carlsson , at t'
                             'he Opening of the Swedish Parliament on Tuesday , 4 '
                             'October , 1988 .\n')

    def test_moses_xml_write_single_file_with_file_names(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src')],
                 write_mode='moses', print_file_names=True,
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '\n<fromDoc>en/1988.xml.gz</fromDoc>\n<toDoc>sv/1988'
                '.xml.gz</toDoc>\n\nStatement of Government Policy by'
                ' the Prime Minister , Mr Ingvar Carlsson , at the Ope'
                'ning of the Swedish Parliament on Tuesday , 4 Octobe'
                'r , 1988 .\tREGERINGSFÖRKLARING .\n')

    def test_moses_xml_write_single_file_with_file_names_unalphabetical(self):
        OpusRead(directory='RF', source='sv', target='en', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src')],
                 write_mode='moses', print_file_names=True,
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1,
                               'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '\n<fromDoc>en/1988.xml.gz</fromDoc>\n<toDoc>sv/1988'
                '.xml.gz</toDoc>\n\nREGERINGSFÖRKLARING .\tStatement '
                'of Government Policy by the Prime Minister , Mr Ingv'
                'ar Carlsson , at the Opening of the Swedish Parliame'
                'nt on Tuesday , 4 October , 1988 .\n')

    def test_moses_xml_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write_mode='moses', root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                'Statement of Government Policy by the Prime Minister , '
                'Mr Ingvar Carlsson , at the Opening of the Swedish Parli'
                'ament on Tuesday , 4 October , 1988 .\t'
                'REGERINGSFÖRKLARING .\n', var)

    def test_moses_xml_print_unalphabetical(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='sv', target='en',
                     maximum=1, write_mode='moses', root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                'REGERINGSFÖRKLARING .\tStatement of Government Policy b'
                'y the Prime Minister , Mr Ingvar Carlsson , at the Openi'
                'ng of the Swedish Parliament on Tuesday , 4 October , 1988 .\n', var)

    def test_moses_xml_print_with_file_names(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write_mode='moses', print_file_names=True,
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n<fromDoc>en/1988.xml.gz</fromDoc>\n<toDoc>sv/1988'
                '.xml.gz</toDoc>\n\nStatement of Government Policy by'
                ' the Prime Minister , Mr Ingvar Carlsson , at the Ope'
                'ning of the Swedish Parliament on Tuesday , 4 Octobe'
                'r , 1988 .\tREGERINGSFÖRKLARING .\n', var)

    def test_moses_raw_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write_mode='moses',
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src'),
                        os.path.join(self.tempdir1, 'test_files', 'test.trg')],
                 preprocess='raw', root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1,
                               'test_files', 'test.src'), 'r') as f:
            self.assertEqual(
                f.read(),
                'Statement of Government Policy by the Prime Minister, '
                'Mr Ingvar Carlsson, at the Opening of the Swedish Parli'
                'ament on Tuesday, 4 October, 1988.\n')
        with open(os.path.join(self.tempdir1,
                               'test_files', 'test.trg'), 'r') as f:
            self.assertEqual(f.read(), 'REGERINGSFÖRKLARING.\n')

    def test_moses_raw_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write_mode='moses', preprocess='raw',
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                'Statement of Government Policy by the Prime Minister, '
                'Mr Ingvar Carlsson, at the Opening of the Swedish Parli'
                'ament on Tuesday, 4 October, 1988.\t'
                'REGERINGSFÖRKLARING.\n', var)

    def test_moses_parsed_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src'),
                        os.path.join(self.tempdir1, 'test_files', 'test.trg')],
                 write_mode='moses', preprocess='parsed', print_annotations=True,
                 source_annotations=['upos', 'feats', 'lemma'],
                 target_annotations=['upos', 'feats', 'lemma'],
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(
                f.read(), 'Statement|NOUN|Number=Sing|st'
                'atement of|ADP|of Government|NOUN|Number=Sing|government'
                ' Policy|NOUN|Number=Sing|policy by|ADP|by the|DET|Definit'
                'e=Def|PronType=Art|the Prime|PROPN|Number=Sing|Prime Min'
                'ister|PROPN|Number=Sing|Minister ,|PUNCT|, Mr|PROPN|Numb'
                'er=Sing|Mr Ingvar|PROPN|Number=Sing|Ingvar Carlsson|PROP'
                'N|Number=Sing|Carlsson ,|PUNCT|, at|ADP|at the|DET|Defin'
                'ite=Def|PronType=Art|the Opening|NOUN|Number=Sing|openin'
                'g of|ADP|of the|DET|Definite=Def|PronType=Art|the Swedis'
                'h|ADJ|Degree=Pos|swedish Parliament|NOUN|Number=Sing|par'
                'liament on|ADP|on Tuesday|PROPN|Number=Sing|Tuesday ,|PU'
                'NCT|, 4|NUM|NumType=Card|4 October|PROPN|Number=Sing|Oct'
                'ober ,|PUNCT|, 1988|NUM|NumType=Card|1988 .|PUNCT|.\n')
        with open(os.path.join(self.tempdir1,
                               'test_files', 'test.trg'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                'REGERINGSFÖRKLARING|NOUN|Case=Nom|Definite=Ind|Gender=Ne'
                'ut|Number=Sing|Regeringsförklaring .|PUNCT|.\n')

    def test_moses_parsed_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write_mode='moses', preprocess='parsed',
                     print_annotations=True,
                     source_annotations=['upos', 'feats', 'lemma'],
                     target_annotations=['upos', 'feats', 'lemma'],
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                'Statement|NOUN|Number=Sing|st'
                'atement of|ADP|of Government|NOUN|Number=Sing|government'
                ' Policy|NOUN|Number=Sing|policy by|ADP|by the|DET|Definit'
                'e=Def|PronType=Art|the Prime|PROPN|Number=Sing|Prime Min'
                'ister|PROPN|Number=Sing|Minister ,|PUNCT|, Mr|PROPN|Numb'
                'er=Sing|Mr Ingvar|PROPN|Number=Sing|Ingvar Carlsson|PROP'
                'N|Number=Sing|Carlsson ,|PUNCT|, at|ADP|at the|DET|Defin'
                'ite=Def|PronType=Art|the Opening|NOUN|Number=Sing|openin'
                'g of|ADP|of the|DET|Definite=Def|PronType=Art|the Swedis'
                'h|ADJ|Degree=Pos|swedish Parliament|NOUN|Number=Sing|par'
                'liament on|ADP|on Tuesday|PROPN|Number=Sing|Tuesday ,|PU'
                'NCT|, 4|NUM|NumType=Card|4 October|PROPN|Number=Sing|Oct'
                'ober ,|PUNCT|, 1988|NUM|NumType=Card|1988 .|PUNCT|.\tREG'
                'ERINGSFÖRKLARING|NOUN|Case=Nom|Definite=Ind|Gender=Ne'
                'ut|Number=Sing|Regeringsförklaring .|PUNCT|.\n', var)

    def test_links_write(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 write_mode='links', root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD'
                ' XML cesAlign//EN" "">\n<cesAlign version="1.0">\n '
                '<linkGrp targType="s" fromDoc="en/1988.xml.gz"'
                ' toDoc="sv/1988.xml.gz">\n'
                '<link certainty="-0.0636364" xtargets="s1.1;s1.1" id="SL1"'
                ' />\n </linkGrp>\n</cesAlign>\n')

    def test_links_write_unalphabetical(self):
        OpusRead(directory='RF', source='sv', target='en',
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 write_mode='links', src_range='1-5', tgt_range='2',
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD'
                ' XML cesAlign//EN" "">\n<cesAlign version="1.0">\n '
                '<linkGrp targType="s" fromDoc="en/1988.xml.gz"'
                ' toDoc="sv/1988.xml.gz">\n'
                '<link certainty="0.188136" xtargets="s4.4 s4.5;s4.4" id="SL10" />\n'
                ' </linkGrp>\n'
                ' <linkGrp targType="s" fromDoc="en/1996.xml.gz" toDoc="sv/1996.xml.gz">\n'
                ' </linkGrp>\n</cesAlign>\n')

    def test_links_print(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, write_mode='links', root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD'
                ' XML cesAlign//EN" "">\n<cesAlign version="1.0">\n '
                '<linkGrp targType="s" fromDoc="en/1988.xml.gz"'
                ' toDoc="sv/1988.xml.gz">\n'
                '<link certainty="-0.0636364" xtargets="s1.1;s1.1" id="SL1"'
                ' />\n </linkGrp>\n</cesAlign>\n', var)

    def test_links_print_unalphabetical(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='sv', target='en',
                     write_mode='links', src_range='1', tgt_range='2',
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD'
                ' XML cesAlign//EN" "">\n<cesAlign version="1.0">\n '
                '<linkGrp targType="s" fromDoc="en/1988.xml.gz"'
                ' toDoc="sv/1988.xml.gz">\n'
                '<link certainty="0.188136" xtargets="s4.4 s4.5;s4.4" id="SL10" />\n'
                ' </linkGrp>\n'
                ' <linkGrp targType="s" fromDoc="en/1996.xml.gz" toDoc="sv/1996.xml.gz">\n'
                ' </linkGrp>\n</cesAlign>\n', var)

    def test_iteration_stops_at_the_end_of_the_document_even_if_max_is_not_filled(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     src_range='2', tgt_range='1', maximum=5,
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                """\n# en/1988.xml.gz\n# sv/1988.xml.gz\n\n=============="""
                """==================\n(src)="s4.4">The army will be reor"""
                """ganized with the aim of making it more effective .\n("""
                """src)="s4.5">It is the Government 's intention to seek """
                """broad solutions in issues that are of importance for o"""
                """ur national security .\n(trg)="s4.4">Det är regeringe"""
                """ns föresats att söka breda lösningar i frågor som är a"""
                """v betydelse för vår nationella säkerhet .\n=========="""
                """======================""", var)
            self.assertIn("""# en/1996.xml.gz\n# sv/1996"""
                          """.xml.gz\n\n================================\n""", var)

    def test_use_given_sentence_alignment_file(self):
        OpusRead(directory='Books', source='eo', target='pt', src_range='2',
                 tgt_range='2', maximum=1, write_mode='links',
                 write=[os.path.join(self.tempdir1, 'test_files', 'testlinks')],
                 root_directory=self.root_directory).printPairs()
        var = pairPrinterToVariable(
            directory='Books', source='eo', target='pt',
            alignment_file=os.path.join(self.tempdir1, 'test_files',
                                        'testlinks'),
            root_directory=self.root_directory)
        self.assertIn(
            '\n# eo/Carroll_Lewis-Alice_in_wonderland.xml.gz\n'
            '# pt/Carroll_Lewis-Alice_in_wonderland.xml.gz\n\n======='
            '=========================\n'
            '(src)="s7.1">( Kiam poste ŝi pripensadis la aferon , ŝaj'
            'nis al ŝi , ke tio estis efektive mirinda , sed en la mo'
            'mento mem , ĝi ŝajnis al ŝi tute ordinara . )\n(src)="s7'
            '.2">Tamen , kiam la kuniklo el sia veŝta poŝo eligis poŝ'
            'horloĝon , kaj , rigardinte ĝin , tuj plirapidis , Alici'
            'o eksaltis sur la piedojn , ĉar subite frapis ŝin la ide'
            'o , ke neniam antaŭe ŝi vidis kuniklon kiu havas veŝtpoŝ'
            'on kaj poŝhorloĝon .\n(trg)="s7.1">Oh , céus !\n(trg)='
            '"s7.2">Irei me atrasar ! " ( quando refletiu sobre isso '
            'depois , ocorreu-lhe que deveria ter reparado nisso , ma'
            's à hora tudo lhe pareceu bastante natural ) ; mas quand'
            'o o Coelho efetivamente tirou um relógio do bolso do col'
            'ete e olhou para ele , se apressando , Alice pôs-se de p'
            'é porque lhe relampagueou pela cabeça que nunca tivera v'
            'isto antes um coelho nem com um bolso de colete , nem co'
            'm um relógio para tirar dele e , ardendo de curiosidade '
            ', correu através do campo atrás dele e felizmente chegou '
            'bem a tempo de o ver pular para dentro de uma grande toc'
            'a de coelho debaixo da cerca .\n========================'
            '========\n', var)

    def test_use_given_sentence_alignment_file_with_lingGrp_end_tag_on_the_same_line_as_link_tag(self):
        OpusRead(directory='RF', source='en', target='sv', src_range='2',
                 tgt_range='1', write_mode='links',
                 write=[os.path.join(self.tempdir1, 'test_files', 'testlinks')],
                 root_directory=self.root_directory).printPairs()
        var = pairPrinterToVariable(directory='RF', source='en', target='sv',
                                    alignment_file=os.path.join(self.tempdir1, 'test_files',
                                                                'testlinks'), root_directory=self.root_directory)
        self.assertIn(
            """\n# en/1988.xml.gz\n# sv/1988.xml.gz\n\n=============="""
            """==================\n(src)="s4.4">The army will be reor"""
            """ganized with the aim of making it more effective .\n("""
            """src)="s4.5">It is the Government 's intention to seek """
            """broad solutions in issues that are of importance for o"""
            """ur national security .\n(trg)="s4.4">Det är regeringe"""
            """ns föresats att söka breda lösningar i frågor som är a"""
            """v betydelse för vår nationella säkerhet .\n=========="""
            """======================\n""", var)
        self.assertIn("""# en/1996.xml.gz\n# sv/1996"""
                      """.xml.gz\n\n================================\n""", var)

    def test_use_given_sentence_alignment_file_and_print_links(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write_mode='links',
                 write=[os.path.join(self.tempdir1, 'test_files', 'testlinks')],
                 root_directory=self.root_directory).printPairs()
        var = pairPrinterToVariable(directory='RF', source='en', target='sv',
                                    write_mode='links',
                                    alignment_file=os.path.join(self.tempdir1, 'test_files',
                                                                'testlinks'),
                                    root_directory=self.root_directory)
        self.assertIn('<?xml version="1.0" encoding="utf-8"?>'
                      '\n<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "'
                      '">\n<cesAlign version="1.0">\n <linkGrp targType="s" fromDoc'
                      '="en/1988.xml.gz" toDoc="sv/1988.xml.gz">\n<link certainty="'
                      '-0.0636364" xtargets="s1.1;s1.1" id="SL1" />\n </linkGrp>\n<'
                      '/cesAlign>\n', var)

    def test_use_given_sentence_alignment_file_and_write_links(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write_mode='links',
                 write=[os.path.join(self.tempdir1, 'test_files', 'testlinks')],
                 root_directory=self.root_directory).printPairs()
        OpusRead(directory='RF', source='en', target='sv', write_mode='links',
                 alignment_file=os.path.join(self.tempdir1, 'test_files',
                                             'testlinks'),
                 write=[os.path.join(self.tempdir1, 'test_files', 'testresult')],
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'testresult'),
                  'r') as f:
            self.assertEqual(
                f.read(), '<?xml version="1.0" encoding="utf-8"?>'
                '\n<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "'
                '">\n<cesAlign version="1.0">\n <linkGrp targType="s" fromDoc="en/1988.xml.gz"'
                ' toDoc="sv/1988.xml.gz">\n<link certainty="'
                '-0.0636364" xtargets="s1.1;s1.1" id="SL1" />\n </linkGrp>\n<'
                '/cesAlign>\n')

    def test_use_given_sentence_alignment_file_and_print_links_Books(self):
        OpusRead(directory='Books', source='eo', target='pt', maximum=1,
                 write_mode='links',
                 write=[os.path.join(self.tempdir1, 'test_files', 'testlinks')],
                 root_directory=self.root_directory).printPairs()
        var = pairPrinterToVariable(directory='Books', source='eo',
                                    target='pt', write_mode='links',
                                    alignment_file=os.path.join(self.tempdir1, 'test_files',
                                                                'testlinks'),
                                    root_directory=self.root_directory)
        self.assertIn('<?xml version="1.0" encoding="utf-8"?>'
                      '\n<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "'
                      '">\n<cesAlign version="1.0">\n <linkGrp targType="s" fromDoc='
                      '"eo/Carroll_Lewis-Alice_in_wonderland.xml.gz" toDoc="pt/Carr'
                      'oll_Lewis-Alice_in_wonderland.xml.gz">\n<link xtargets="s1;'
                      's1" id="SL1" />\n </linkGrp>\n</cesAlign>\n', var)

    def test_use_given_sentence_alignment_file_and_write_links_Books(self):
        OpusRead(directory='Books', source='eo', target='pt', maximum=1,
                 write_mode='links',
                 write=[os.path.join(self.tempdir1, 'test_files', 'testlinks')],
                 root_directory=self.root_directory).printPairs()
        OpusRead(directory='Books', source='eo', target='pt',
                 write_mode='links', alignment_file=os.path.join(self.tempdir1,
                                                                 'test_files', 'testlinks'),
                 write=[os.path.join(self.tempdir1, 'test_files', 'testresult')],
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'testresult'),
                  'r') as f:
            self.assertEqual(
                f.read(), '<?xml version="1.0" encoding="utf-8"?>'
                '\n<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "'
                '">\n<cesAlign version="1.0">\n <linkGrp targType="s" from'
                'Doc="eo/Carroll_Lewis-Alice_in_wonderland.xml.gz" toDoc='
                '"pt/Carroll_Lewis-Alice_in_wonderland.xml.gz">\n<link x'
                'targets="s1;s1" id="SL1" />\n </linkGrp>\n</cesAlign>\n')

    def test_checks_first_whether_documents_are_in_path(self):
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n<linkGrp fromDoc="test_files/'
                'test_en" toDoc="test_files/test_fi" >\n<link xtargets='
                '"s1;s1"/>\n </linkGrp>+\n</cesAlign>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s>\n </body>\n</text>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n <body>\n'
                '<s id="s1">\n <w>test_fi1</w>\n <w>test_fi2'
                '</w>\n</s>\n </body>\n</text>')

        var = pairPrinterToVariable(directory='Books', source='en',
                                    target='fi', alignment_file=os.path.join(self.tempdir1,
                                                                             'test_files', 'testlinks'),
                                    download_dir=self.tempdir1)
        self.assertIn(
            '\n# test_files/test_en\n# test_files/test_fi\n\n'
            '================================\n(src)="s1">test_en1 test_en2\n'
            '(trg)="s1">test_fi1 test_fi2'
            '\n================================\n', var)

    def test_open_documents_from_specifed_zips(self):
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n<linkGrp fromDoc="test_files/'
                'test_en" toDoc="test_files/test_fi" >\n<link xtargets='
                '"s1;s1"/>\n </linkGrp>+\n</cesAlign>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s>\n </body>\n</text>')
        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_en.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                     arcname=os.path.join('test_files', 'test_en'))
        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n <body>\n'
                '<s id="s1">\n <w>test_fi1</w>\n <w>test_fi2'
                '</w>\n</s>\n </body>\n</text>')
        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_fi.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                     arcname=os.path.join('test_files', 'test_fi'))

        var = pairPrinterToVariable(directory='Books', source='en',
                                    target='fi', alignment_file=os.path.join(self.tempdir1,
                                                                             'test_files', 'testlinks'),
                                    source_zip = os.path.join(self.tempdir1, 'test_en.zip'),
                                    target_zip = os.path.join(self.tempdir1, 'test_fi.zip'))
        self.assertIn(
            '\n# test_files/test_en\n# test_files/test_fi\n\n'
            '================================\n(src)="s1">test_en1 test_en2\n'
            '(trg)="s1">test_fi1 test_fi2'
            '\n================================\n', var)

    def test_try_to_open_wrongly_named_docs_from_specifed_source_zip(self):
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n<linkGrp fromDoc="test_files/'
                'test_en" toDoc="test_files/test_fi" >\n<link xtargets='
                '"s1;s1"/>\n </linkGrp>+\n</cesAlign>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s>\n </body>\n</text>')
        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_en.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                     arcname=os.path.join('test_files', 'test_un'))
        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n <body>\n'
                '<s id="s1">\n <w>test_fi1</w>\n <w>test_fi2'
                '</w>\n</s>\n </body>\n</text>')
        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_fi.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                     arcname=os.path.join('test_files', 'test_fi'))

        with mock.patch('sys.stderr', new=io.StringIO()) as output:
            OpusRead(directory='Books', source='en',
                     target='fi', alignment_file=os.path.join(self.tempdir1,
                                                              'test_files', 'testlinks'),
                     source_zip = os.path.join(self.tempdir1, 'test_en.zip'),
                     target_zip = os.path.join(self.tempdir1, 'test_fi.zip')).printPairs()
            var = output.getvalue()
            self.assertIn("\nThere is no item named 'test_files/test_en' "
                          "in the archive '"+os.path.join(self.tempdir1, 'test_en.zip')+"'\n"
                          "Continuing from next sentence file pair.\n", var)

    def test_try_to_open_wrongly_named_docs_from_specifed_target_zip(self):
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n<linkGrp fromDoc="test_files/'
                'test_en" toDoc="test_files/test_fi" >\n<link xtargets='
                '"s1;s1"/>\n </linkGrp>+\n</cesAlign>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s>\n </body>\n</text>')
        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_en.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                     arcname=os.path.join('test_files', 'test_en'))
        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n <body>\n'
                '<s id="s1">\n <w>test_fi1</w>\n <w>test_fi2'
                '</w>\n</s>\n </body>\n</text>')
        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_fi.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                     arcname=os.path.join('test_files', 'test_un'))

        with mock.patch('sys.stderr', new=io.StringIO()) as output:
            OpusRead(directory='Books', source='en',
                     target='fi', alignment_file=os.path.join(self.tempdir1,
                                                              'test_files', 'testlinks'),
                     source_zip = os.path.join(self.tempdir1, 'test_en.zip'),
                     target_zip = os.path.join(self.tempdir1, 'test_fi.zip')).printPairs()
            var = output.getvalue()
            self.assertIn("\nThere is no item named 'test_files/test_fi' "
                          "in the archive '"+os.path.join(self.tempdir1, 'test_fi.zip')+"'\n"
                          "Continuing from next sentence file pair.\n", var)

    def test_checks_first_whether_documents_are_in_path_gz(self):
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n<linkGrp fromDoc="test_files/'
                'test_en.gz" toDoc="test_files/test_fi.gz" >\n<link '
                'xtargets="s1;s1"/>\n </linkGrp>+\n</cesAlign>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s>\n </body>\n</text>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n <body>\n'
                '<s id="s1">\n <w>test_fi1</w>\n <w>test_fi2'
                '</w>\n</s>\n </body>\n</text>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'rb') as f:
            with gzip.open(os.path.join(self.tempdir1, 'test_files',
                                        'test_en.gz'), 'wb') as gf:
                shutil.copyfileobj(f, gf)
        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'rb') as f:
            with gzip.open(os.path.join(self.tempdir1,
                                        'test_files', 'test_fi.gz'), 'wb') as gf:
                shutil.copyfileobj(f, gf)

        var = pairPrinterToVariable(directory='Books', source='eo',
                                    target='pt', alignment_file=os.path.join(self.tempdir1,
                                                                             'test_files', 'testlinks'), download_dir=self.tempdir1,
                                    root_directory=self.root_directory)
        self.assertIn(
            '\n# test_files/test_en.gz\n# test_files/test_fi.gz\n\n'
            '================================\n(src)="s1">test_en1 test_en2\n'
            '(trg)="s1">test_fi1 test_fi2'
            '\n================================\n', var)

    def test_filtering_by_src_cld2(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, src_cld2=['en', '0.98'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz\n'
                '# sv/1996.xml.gz\n'
                '\n================================'
                '\n(src)="s5.0">Mr. Sherlock Holmes'
                '\n(trg)="s5.0">Herra Sherlock Holmes'
                '\n================================\n', var)

    def test_filtering_by_trg_cld2(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, trg_cld2=['ia', '0'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz\n'
                '# sv/1996.xml.gz\n'
                '\n================================'
                '\n(src)="s4">Chapter 1 Mr. Sherlock Holmes'
                '\n(trg)="s4">Herra Sherlock Holmes .'
                '\n================================\n', var)

    def test_filtering_by_src_langid(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, src_langid=['de', '0'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz\n'
                '# sv/1996.xml.gz\n'
                '\n================================'
                '\n(src)="s167.0">" Excellent !'
                '\n(trg)="s167.0">" Erinomaista .'
                '\n================================\n', var)

    def test_filtering_by_trg_langid(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, trg_langid=['et', '0'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz\n'
                '# sv/1996.xml.gz\n'
                '\n================================'
                '\n(src)="s4">Chapter 1 Mr. Sherlock Holmes'
                '\n(trg)="s4">Herra Sherlock Holmes .'
                '\n================================\n', var)

    def test_filtering_by_lang_labels(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, src_cld2=['un', '0'],
                     trg_cld2=['fi', '0.97'], src_langid=['en', '0.17'],
                     trg_langid=['fi', '1'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz\n'
                '# sv/1996.xml.gz\n'
                '\n================================'
                '\n(src)="s8.1">I believe'
                '\n(trg)="s8.1">Luulenpa että sinulla'
                '\n================================\n', var)

    def test_filtering_by_lang_labels_nonalphabetical_lang_order(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='sv', target='en',
                     release='v1', maximum=1, trg_cld2=['un', '0'],
                     src_cld2=['fi', '0.97'], trg_langid=['en', '0.17'],
                     src_langid=['fi', '1'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment_nonalpha.xml'),
                     download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# sv/1996.xml.gz\n'
                '# en/1996.xml.gz\n'
                '\n================================'
                '\n(src)="s8.1">Luulenpa että sinulla'
                '\n(trg)="s8.1">I believe'
                '\n================================\n', var)

    def test_filtering_by_lang_labels_no_matches_found(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, src_cld2=['fi', '2'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz\n'
                '# sv/1996.xml.gz\n'
                '\n================================\n', var)

    def test_filtering_by_src_cld2_print_links(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, src_cld2=['en', '0.98'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     write_mode='links', download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAli'
                'gn PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n<cesAlign '
                'version="1.0">', var)
            self.assertIn(
                ' <linkGrp targType="s" fromDoc="en/1996.xml.gz" toDoc="sv'
                '/1996.xml.gz">\n<link xtargets="s5.0;s5.0" id="SL5.0" />'
                '\n </linkGrp>\n</cesAlign>\n', var)

    def test_filtering_by_lang_labels_print_links(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, src_cld2=['un', '0'],
                     trg_cld2=['fi', '0.97'], src_langid=['en', '0.17'],
                     trg_langid=['fi', '1'],
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     write_mode='links', download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAli'
                'gn PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n<cesAlign '
                'version="1.0">', var)
            self.assertIn(
                ' <linkGrp targType="s" fromDoc="en/1996.xml.gz" toDoc="sv'
                '/1996.xml.gz">\n<link xtargets="s8.1;s8.1" id="SL8.1" />'
                '\n </linkGrp>\n</cesAlign>\n', var)

    def test_filtering_by_lang_labels_write_links(self):
        OpusRead(directory='RF', source='en', target='sv',
                 release='v1', maximum=1, src_cld2=['un', '0'],
                 trg_cld2=['fi', '0.97'], src_langid=['en', '0.17'],
                 trg_langid=['fi', '1'],
                 alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                 write=[os.path.join(self.tempdir1, 'test_files', 'result')],
                 write_mode='links', download_dir=self.tempdir1).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAli'
                'gn PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n<cesAlign '
                'version="1.0">\n'
                ' <linkGrp targType="s" fromDoc="en/1996.xml.gz" toDoc="sv'
                '/1996.xml.gz">\n<link xtargets="s8.1;s8.1" id="SL8.1" />'
                '\n </linkGrp>\n</cesAlign>\n')

    def test_use_given_zip_files(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     maximum=1, source_zip=os.path.join(self.tempdir1, 'en.zip'),
                     target_zip=os.path.join(self.tempdir1, 'sv.zip'),
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment.xml'),
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz'
                '\n# sv/1996.xml.gz'
                '\n\n================================'
                '\n(src)="s1">Source&<>"\' : manybooks.netAudiobook available here'
                '\n(trg)="s1">Source : Project Gutenberg'
                '\n================================\n', var)

    def test_use_given_zip_files_unalphabetical(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', target='sv', source='en',
                     maximum=1, target_zip=os.path.join(self.tempdir1, 'en.zip'),
                     source_zip=os.path.join(self.tempdir1, 'sv.zip'),
                     alignment_file=os.path.join(self.tempdir1, 'books_alignment_nonalpha.xml'),
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# sv/1996.xml.gz'
                '\n# en/1996.xml.gz'
                '\n\n================================'
                '\n(src)="s1">Source : Project Gutenberg'
                '\n(trg)="s1">Source&<>"\' : manybooks.netAudiobook available here'
                '\n================================\n', var)

    @mock.patch('opustools.opus_get.input', create=True)
    def test_alignment_file_not_found(self, mocked_input):
        mocked_input.side_effect = ['y', 'n']
        pairPrinterToVariable(directory='RF', source='en', target='sv', maximum=1,
                              alignment_file=os.path.join(self.tempdir1, 'unfound.xml.gz'),
                              download_dir=self.tempdir1, root_directory=self.root_directory,
                              range_downloads=False)
        os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_en-sv.xml.gz'))
        os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_en.zip'))
        os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_sv.zip'))

        with self.assertRaises(FileNotFoundError):
            pairPrinterToVariable(directory='RF', source='en', target='sv',
                                  maximum=1,
                                  alignment_file=os.path.join(self.tempdir1, 'unfound.xml.gz'),
                                  range_downloads=False)

    def test_alignment_file_not_found_no_prompt(self):
        opr = OpusRead(directory='RF', source='en', target='sv', maximum=1,
                       alignment_file=os.path.join(self.tempdir1, 'unfound.xml.gz'),
                       suppress_prompts=True, download_dir=self.tempdir1,
                       root_directory=self.root_directory, range_downloads=False)
        opr.printPairs()
        self.assertTrue(os.path.isfile(os.path.join(self.tempdir1,
                                                    'RF_latest_xml_en-sv.xml.gz')))
        self.assertTrue(os.path.isfile(os.path.join(self.tempdir1,
                                                    'RF_latest_xml_en.zip')))
        self.assertTrue(os.path.isfile(os.path.join(self.tempdir1,
                                                    'RF_latest_xml_sv.zip')))
        os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_en-sv.xml.gz'))
        os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_en.zip'))
        os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_sv.zip'))

    def test_id_file_printing(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 attribute='certainty', threshold='1',
                 write_ids=os.path.join(self.tempdir1, 'test_files', 'test.id'),
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1,
                               'test_files', 'test.id')) as id_file:
            self.assertEqual(id_file.read(), 'en/1988.xml.gz\tsv/1988'
                             '.xml.gz\ts3.2\ts3.2\t1.14214\n')

    def test_id_file_printing_unalphabetical(self):
        OpusRead(directory='RF', source='sv', target='en', maximum=1,
                 src_range='1', tgt_range='2', attribute='certainty',
                 threshold='0.1',
                 write_ids=os.path.join(self.tempdir1, 'test_files', 'test.id'),
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(
                self.tempdir1, 'test_files', 'test.id')) as id_file:
            self.assertEqual(id_file.read(), 'sv/1988.xml.gz\ten/1988'
                             '.xml.gz\ts4.4\ts4.4 s4.5\t0.188136\n')

    def test_id_file_printing_with_no_attribute(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write_ids=os.path.join(self.tempdir1, 'test_files', 'test.id'),
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(
                self.tempdir1, 'test_files/test.id')) as id_file:
            self.assertEqual(id_file.read(), 'en/1988.xml.gz\tsv/1988'
                             '.xml.gz\ts1.1\ts1.1\tNone\n')

    def test_id_file_printing_with_attribute_no_threshold(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 attribute='certainty',
                 write_ids=os.path.join(self.tempdir1, 'test_files', 'test.id'),
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(
                self.tempdir1, 'test_files/test.id')) as id_file:
            self.assertEqual(id_file.read(), 'en/1988.xml.gz\tsv/1988'
                             '.xml.gz\ts1.1\ts1.1\t-0.0636364\n')

    def test_id_file_printing_with_invalid_attribute(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 attribute='asfg',
                 write_ids=os.path.join(self.tempdir1, 'test_files', 'test.id'),
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(
                self.tempdir1, 'test_files/test.id')) as id_file:
            self.assertEqual(id_file.read(), 'en/1988.xml.gz\tsv/1988'
                             '.xml.gz\ts1.1\ts1.1\tNone\n')

    def test_id_file_printing_with_only_threshold(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 threshold='0',
                 write_ids=os.path.join(self.tempdir1, 'test_files', 'test.id'),
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(
                self.tempdir1, 'test_files/test.id')) as id_file:
            self.assertEqual(id_file.read(), 'en/1988.xml.gz\tsv/1988'
                             '.xml.gz\ts1.1\ts1.1\tNone\n')

    def test_writing_time_tags_xml(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='OpenSubtitles', source='eo',
                     target='tl', maximum=1, release='v2018', preserve_inline_tags=True,
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# eo/2009/1187043/6483790.xml.gz\n'
                '# tl/2009/1187043/6934998.xml.gz\n\n'
                '================================\n(src)="1"><time id="T1'
                'S" value="00:00:06,849" /> Ĉiuj nomoj , roluloj kaj evento'
                'j reprezentitaj en ĉi tiu filmo estas fikciaj .\n========'
                '========================\n', var)

    def test_writing_time_tags_raw(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='OpenSubtitles', source='eo',
                     target='tl', maximum=1, release='v2018', preserve_inline_tags=True,
                     preprocess='raw',
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# eo/2009/1187043/6483790.xml.gz\n'
                '# tl/2009/1187043/6934998.xml.gz\n\n'
                '================================\n(src)="1"><time id="T1'
                'S" value="00:00:06,849" /> Ĉiuj nomoj, roluloj kaj evento'
                'j reprezentitaj en ĉi tiu filmo estas fikciaj.\n========'
                '========================\n', var)

    def test_escape_characters_when_write_mode_tmx(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, write_mode='tmx',
                     download_dir=self.tempdir1,
                     alignment_file=os.path.join(self.tempdir1,
                                                 'books_alignment.xml')).printPairs()
            var = output.getvalue()
            self.assertIn('<?xml version="1.0" encoding="utf-8"?>'
                          '\n<tmx version="1.4.">\n<header srclang="en"'
                          '\n\tadminlang="en"\n\tsegtype="sentence"'
                          '\n\tdatatype="PlainText" />\n\t<body>', var)
            self.assertIn(
                '<tuv xml:lang="en"><seg>Source&amp;&lt;&gt;"\' : '
                'manybooks.netAudiobook available here</seg></tuv>'
                '\n\t\t\t<tuv xml:lang="sv"><seg>Source : Project Gutenberg</seg>'
                '</tuv>\n\t\t</tu>\n\t</body>\n</tmx>\n', var)

    def test_open_predownloaded_alignment_file(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     release='v1', maximum=1, download_dir=self.tempdir1).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz'
                '\n# sv/1996.xml.gz'
                '\n\n================================'
                '\n(src)="s1">Source&<>"\' : manybooks.netAudiobook available here'
                '\n(trg)="s1">Source : Project Gutenberg'
                '\n================================\n', var)

    def test_download_zip_files_no_prompt(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='fr', target='sv',
                     maximum=1, download_dir=self.tempdir1, suppress_prompts=True,
                     root_directory=self.root_directory,
                     range_downloads=False).printPairs()
            var = output.getvalue()
            self.assertIn(
                '(src)="s1.1">Declaration de Politique Générale du '
                'Gouvernement présentée mardi 4 octobre 1988 devant le '
                'Riksdag par Monsieur Ingvar Carlsson , Premier Ministre .\n'
                '(trg)="s1.1">REGERINGSFÖRKLARING .\n'
                '================================\n', var)
            os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_fr.zip'))
            os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_sv.zip'))
            os.remove(os.path.join(self.tempdir1, 'RF_latest_xml_fr-sv.xml.gz'))

    def test_zip_files_not_found_no_prompt(self):
        with self.assertRaises(FileNotFoundError):
            OpusRead(directory='RF', source='fi', target='sv',
                     maximum=1, download_dir=self.tempdir1, suppress_prompts=True,
                     root_directory=self.root_directory).printPairs()

        with self.assertRaises(FileNotFoundError):
            OpusRead(directory='RF', source='ab', target='cd',
                     maximum=1, download_dir=self.tempdir1, suppress_prompts=True,
                     root_directory=self.root_directory).printPairs()

    def test_alignment_file_could_not_be_parsed(self):
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n<linkGrp fromDoc="test_files/'
                'test_en" toDoc="test_files/test_fi" >\n<link xtargets='
                '"s1;s1"/>\n </linkGrp></linkGrp>\n</cesAlign>')
        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s>\n </body>\n</text>')
        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_en.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                     arcname=os.path.join('test_files', 'test_en'))
        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n <body>\n'
                '<s id="s1">\n <w>test_fi1</w>\n <w>test_fi2'
                '</w>\n</s>\n </body>\n</text>')
        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_fi.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                     arcname=os.path.join('test_files', 'test_fi'))

        with self.assertRaises(AlignmentParserError):
            OpusRead(directory='Books', source='en',
                     target='fi', alignment_file=os.path.join(self.tempdir1,
                                                              'test_files', 'testlinks'),
                     source_zip = os.path.join(self.tempdir1, 'test_en.zip'),
                     target_zip = os.path.join(self.tempdir1, 'test_fi.zip')
                     ).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n<linkGrp fromDoc="test_files/'
                'test_en" toDoc="test_files/test_fi" >\n<link xtargets='
                '"s1;s1"/>\n </linkGrp\n</cesAlign>')
        with self.assertRaises(AlignmentParserError):
            OpusRead(directory='Books', source='en',
                     target='fi', alignment_file=os.path.join(self.tempdir1,
                                                              'test_files', 'testlinks'),
                     source_zip = os.path.join(self.tempdir1, 'test_en.zip'),
                     target_zip = os.path.join(self.tempdir1, 'test_fi.zip')
                     ).printPairs()

    def test_sentence_file_could_not_be_parsed(self):
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n'
                '<linkGrp fromDoc="test_files/test_en" toDoc="test_files/test_fi" >\n'
                '<link xtargets="s1;s1"/>\n'
                ' </linkGrp>\n'
                '<linkGrp fromDoc="test_files/invalid_en" toDoc="test_files/test_fi" >\n'
                '<link xtargets="s1;s1"/>\n'
                ' </linkGrp>\n'
                '<linkGrp fromDoc="test_files/test_en" toDoc="test_files/test_fi" >\n'
                '<link xtargets="s1;s1"/>\n'
                ' </linkGrp>\n'
                '<linkGrp fromDoc="test_files/no_file" toDoc="test_files/test_fi" >\n'
                '<link xtargets="s1;s1"/>\n'
                ' </linkGrp>\n'
                '<linkGrp fromDoc="test_files/test_en" toDoc="test_files/test_fi" >\n'
                '<link xtargets="s1;s1"/>\n'
                ' </linkGrp>\n'
                '</cesAlign>')

        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s>\n </body>\n</text>')

        with open(os.path.join(self.tempdir1, 'test_files', 'invalid_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s><s>\n </body>\n</text>')

        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_en.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                     arcname=os.path.join('test_files', 'test_en'))
            zf.write(os.path.join(self.tempdir1, 'test_files', 'invalid_en'),
                     arcname=os.path.join('test_files', 'invalid_en'))

        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n <body>\n'
                '<s id="s1">\n <w>test_fi1</w>\n <w>test_fi2'
                '</w>\n</s>\n </body>\n</text>')

        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_fi.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                     arcname=os.path.join('test_files', 'test_fi'))

        with mock.patch('sys.stdout', new=io.StringIO()) as output, \
             mock.patch('sys.stderr', new=io.StringIO()) as errors:
            OpusRead(
                directory='Books', source='en',
                target='fi', alignment_file=os.path.join(self.tempdir1,
                                                         'test_files', 'testlinks'),
                source_zip = os.path.join(self.tempdir1, 'test_en.zip'),
                target_zip = os.path.join(self.tempdir1, 'test_fi.zip')).printPairs()
            var = output.getvalue()
            err = errors.getvalue()
            self.assertIn('\n# test_files/test_en\n'
                          '# test_files/test_fi\n\n'
                          '================================\n'
                          '(src)="s1">test_en1 test_en2\n'
                          '(trg)="s1">test_fi1 test_fi2\n'
                          '================================', var)
            self.assertIn(
                'Error while parsing sentence file: Document '
                "'test_files/invalid_en' could not be parsed: mismatched "
                'tag: line 8, column 3\n'
                'Continuing from next sentence file pair.', err)
            self.assertIn(
                "There is no item named 'test_files/no_file' in the archive "
                "'"+os.path.join(self.tempdir1, 'test_en.zip')+"'\n"
                'Continuing from next sentence file pair.', err)

    def test_leave_non_alignments_out(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     alignment_file=os.path.join(self.tempdir1, 'non_alignment.xml'),
                     leave_non_alignments_out=True,
                     root_directory=self.root_directory).printPairs()
            var = output.getvalue()
            self.assertIn(
                '\n# en/1996.xml.gz'
                '\n# sv/1996.xml.gz'
                '\n\n================================', var)
            self.assertIn(
                '\n(src)="s5.0">'
                '\n(trg)="s5.0">'
                '\n================================\n', var)

    def test_change_moses_delimiter(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write=[os.path.join(self.tempdir1, 'test_files', 'test.src')],
                 write_mode='moses', root_directory=self.root_directory,
                 change_moses_delimiter=' ||| ').printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test.src'),
                  'r') as f:
            self.assertEqual(f.read(),
                             'Statement of Government Policy by the Prime Minister , '
                             'Mr Ingvar Carlsson , at the Opening of the Swedish Parli'
                             'ament on Tuesday , 4 October , 1988 . ||| REGERINGSFÖRK'
                             'LARING .\n')

    def test_change_annotation_delimiter(self):
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 preprocess='parsed', print_annotations=True,
                 source_annotations=['upos', 'feats', 'lemma'],
                 target_annotations=['upos', 'feats', 'lemma'],
                 change_annotation_delimiter='#',
                 write=[os.path.join(self.tempdir1, 'test_files', 'test_result')],
                 root_directory=self.root_directory).printPairs()
        with open(os.path.join(self.tempdir1, 'test_files', 'test_result'),
                  'r') as f:
            self.assertEqual(
                f.read(),
                '\n# en/1988.xml.gz\n# sv/1988.xml.gz\n\n'
                '================================'
                '\n(src)="s1.1">Statement#NOUN#Number=Sing#statement '
                'of#ADP#of Government#NOUN#Number=Sing#government Pol'
                'icy#NOUN#Number=Sing#policy by#ADP#by the#DET#Defini'
                'te=Def|PronType=Art#the Prime#PROPN#Number=Sing#Prim'
                'e Minister#PROPN#Number=Sing#Minister ,#PUNCT#, Mr#P'
                'ROPN#Number=Sing#Mr Ingvar#PROPN#Number=Sing#Ingvar '
                'Carlsson#PROPN#Number=Sing#Carlsson ,#PUNCT#, at#ADP'
                '#at the#DET#Definite=Def|PronType=Art#the Opening#NO'
                'UN#Number=Sing#opening of#ADP#of the#DET#Definite=De'
                'f|PronType=Art#the Swedish#ADJ#Degree=Pos#swedish Pa'
                'rliament#NOUN#Number=Sing#parliament on#ADP#on Tuesd'
                'ay#PROPN#Number=Sing#Tuesday ,#PUNCT#, 4#NUM#NumType'
                '=Card#4 October#PROPN#Number=Sing#October ,#PUNCT#, '
                '1988#NUM#NumType=Card#1988 .#PUNCT#.\n(trg)="s1.1">R'
                'EGERINGSFÖRKLARING#NOUN#Case=Nom|Definite=Ind|Gender'
                '=Neut|Number=Sing#Regeringsförklaring .#PUNCT#.'
                '\n================================\n')

    def test_continue_after_empty_linkGrp(self):
        with open(os.path.join(self.tempdir1, 'test_files', 'testlinks'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE cesAlign '
                'PUBLIC "-//CES//DTD XML cesAlign//EN" "">'
                '\n<cesAlign version="1.0">\n'
                '<linkGrp fromDoc="test_files/test_en" toDoc="test_files/test_fi" >\n'
                '<link xtargets="s1;s1"/>\n'
                ' </linkGrp>\n'
                '<linkGrp fromDoc="test_files/test_en" toDoc="test_files/test_fi" >\n'
                ' </linkGrp>\n'
                '<linkGrp fromDoc="test_files/test_en" toDoc="test_files/test_fi" >\n'
                '<link xtargets="s1;s1"/>\n'
                ' </linkGrp>\n'
                '</cesAlign>')

        with open(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n'
                '<body>\n<s id="s1">\n <w>test_en1</w>\n <w>test_en2'
                '</w>\n</s>\n </body>\n</text>')

        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_en.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_en'),
                     arcname=os.path.join('test_files', 'test_en'))

        with open(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                  'w') as f:
            f.write(
                '<?xml version="1.0" encoding="utf-8"?>\n<text>\n <body>\n'
                '<s id="s1">\n <w>test_fi1</w>\n <w>test_fi2'
                '</w>\n</s>\n </body>\n</text>')

        with zipfile.ZipFile(os.path.join(self.tempdir1, 'test_fi.zip'),
                             'w') as zf:
            zf.write(os.path.join(self.tempdir1, 'test_files', 'test_fi'),
                     arcname=os.path.join('test_files', 'test_fi'))

        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='Books', source='en',
                     target='fi', alignment_file=os.path.join(self.tempdir1,
                                                              'test_files', 'testlinks'),
                     source_zip = os.path.join(self.tempdir1, 'test_en.zip'),
                     target_zip = os.path.join(self.tempdir1, 'test_fi.zip')).printPairs()
            var = output.getvalue()

        self.assertIn(
            '\n# test_files/test_en\n'
            '# test_files/test_fi\n\n'
            '================================\n'
            '(src)="s1">test_en1 test_en2\n'
            '(trg)="s1">test_fi1 test_fi2\n'
            '================================', var)
        self.assertIn(
            '# test_files/test_en\n'
            '# test_files/test_fi\n\n'
            '================================', var)
        self.assertIn(
            '# test_files/test_en\n'
            '# test_files/test_fi\n\n'
            '================================\n'
            '(src)="s1">test_en1 test_en2\n'
            '(trg)="s1">test_fi1 test_fi2\n'
            '================================', var)

    def test_get_documents_by_regex(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     root_directory=self.root_directory, n='19').printPairs()
            var = output.getvalue()
            self.assertIn('# en/1988.xml.gz', var)
            self.assertIn('# en/1996.xml.gz', var)
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     root_directory=self.root_directory, n='88').printPairs()
            var = output.getvalue()
            self.assertIn('# en/1988.xml.gz', var)
            self.assertNotIn('# en/1996.xml.gz', var)
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     root_directory=self.root_directory, n='96').printPairs()
            var = output.getvalue()
            self.assertNotIn('# en/1988.xml.gz', var)
            self.assertIn('# en/1996.xml.gz', var)

    def test_skip_documents_by_regex(self):
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     root_directory=self.root_directory, N='19').printPairs()
            var = output.getvalue()
            self.assertNotIn('# en/1988.xml.gz', var)
            self.assertNotIn('# en/1996.xml.gz', var)
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     root_directory=self.root_directory, N='88').printPairs()
            var = output.getvalue()
            self.assertNotIn('# en/1988.xml.gz', var)
            self.assertIn('# en/1996.xml.gz', var)
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv',
                     root_directory=self.root_directory, N='96').printPairs()
            var = output.getvalue()
            self.assertIn('# en/1988.xml.gz', var)
            self.assertNotIn('# en/1996.xml.gz', var)

    def test_moses_preprocessing_defaultnames(self):
        with self.assertLogs('opustools.opus_read', level=logging.INFO) as cm:
            OpusRead(directory='RF', source='en', target='sv',
                     download_dir=self.tempdir1, suppress_prompts=True,
                     root_directory=self.root_directory, preprocess='moses').printPairs()
            full_log = '\n'.join(cm.output)
            logging.warning(full_log)
            self.assertIn('Moses files written to ', full_log)
            self.assertIn('RF.en-sv.en', full_log)
            self.assertIn('RF.en-sv.sv', full_log)
            logging.warning(os.listdir(self.tempdir1))
        with open(os.path.join(self.tempdir1, 'RF.en-sv.en')) as moses_en:
            self.assertEqual(moses_en.readlines()[0][:41], 'Statement of Government Policy by the Pri')
        with open(os.path.join(self.tempdir1, 'RF.en-sv.sv')) as moses_sv:
            self.assertEqual(moses_sv.readlines()[0][:41], 'REGERINGSFÖRKLARING.\n')

    def test_moses_preprocessing_singlefile(self):
        with self.assertLogs('opustools.opus_read', level=logging.INFO) as cm:
            OpusRead(directory='RF', source='en', target='sv',
                     download_dir=self.tempdir1, suppress_prompts=True,
                     root_directory=self.root_directory, preprocess='moses',
                     write=[os.path.join(self.tempdir1, 'rf.moses')]).printPairs()
            full_log = '\n'.join(cm.output)
            self.assertIn('"moses" preprocessing requires two output file '
                          'names. Using default names.', full_log)
            self.assertIn('Moses files written to ', full_log)
            self.assertIn('RF.en-sv.en', full_log)
            self.assertIn('RF.en-sv.sv', full_log)

    def test_moses_preprocessing_twofiles(self):
        with self.assertLogs('opustools.opus_read', level=logging.INFO) as cm:
            OpusRead(directory='RF', source='en', target='sv',
                     download_dir=self.tempdir1, suppress_prompts=True,
                     root_directory=self.root_directory, preprocess='moses',
                     write=[os.path.join(self.tempdir1, 'rf.moses.en'),
                            os.path.join(self.tempdir1, 'rf.moses.sv')]).printPairs()
            full_log = '\n'.join(cm.output)
            self.assertIn('Moses files written to ', full_log)
            self.assertIn('rf.moses.en', full_log)
            self.assertIn('rf.moses.sv', full_log)

    def test_moses_preprocessing_switchlangs(self):
        OpusRead(directory='RF', source='sv', target='en',
                 download_dir=self.tempdir1, suppress_prompts=True,
                 root_directory=self.root_directory, preprocess='moses',
                 write=[os.path.join(self.tempdir1, 'rf.moses.sv'),
                        os.path.join(self.tempdir1, 'rf.moses.en')]).printPairs()
        with open(os.path.join(self.tempdir1, 'rf.moses.en')) as moses_en:
            self.assertEqual(moses_en.readlines()[0][:41], 'Statement of Government Policy by the Pri')
        with open(os.path.join(self.tempdir1, 'rf.moses.sv')) as moses_sv:
            self.assertEqual(moses_sv.readlines()[0][:41], 'REGERINGSFÖRKLARING.\n')

    def moses_doc_level_result(self):
        return ['e1.1 e1.2 e1.3 e1.4 e1.5\tf1.1 f1.2 f1.3 f1.4 f1.5\n',
                'e2.1 e2.2 e2.3 e2.4 e2.5\tf2.1 f2.2 f2.3 f2.4 f2.5\n',
                'e3.1 e3.2 e3.3 e3.4 e3.5\t\n',
                '\tf3.1 f3.2 f3.3 f3.4 f3.5\n',
                'e4.1 e4.2 e4.3 e4.4 e4.5\tf4.1 f4.2 f4.3 f4.4 f4.5\n',
                'e5.1 e5.2 e5.3 e5.4 e5.5\t\n',
                '\tf5.1 f5.2 f5.3 f5.4 f5.5\n',
                '\n',
                'e1.1 e1.2 e1.3 e1.4 e1.5\t\n',
                '\tf1.1 f1.2 f1.3 f1.4 f1.5\n',
                'e2.1 e2.2 e2.3 e2.4 e2.5\tf2.1 f2.2 f2.3 f2.4 f2.5 f3.1 f3.2 f3.3 f3.4 f3.5\n',
                'e3.1 e3.2 e3.3 e3.4 e3.5\t\n',
                'e4.1 e4.2 e4.3 e4.4 e4.5 e5.1 e5.2 e5.3 e5.4 e5.5\tf4.1 f4.2 f4.3 f4.4 f4.5\n',
                '\tf5.1 f5.2 f5.3 f5.4 f5.5\n',
                '\n',
                '\tf1.1 f1.2 f1.3 f1.4 f1.5\n',
                'e1.1 e1.2 e1.3 e1.4 e1.5 e2.1 e2.2 e2.3 e2.4 e2.5\tf2.1 f2.2 f2.3 f2.4 f2.5\n',
                'e3.1 e3.2 e3.3 e3.4 e3.5\tf3.1 f3.2 f3.3 f3.4 f3.5\n',
                'e4.1 e4.2 e4.3 e4.4 e4.5\t\n',
                'e5.1 e5.2 e5.3 e5.4 e5.5\t\n',
                '\tf4.1 f4.2 f4.3 f4.4 f4.5\n',
                '\tf5.1 f5.2 f5.3 f5.4 f5.5\n',
                '\n']

    def doc_level_docs(self):
        docs = []
        src = []
        trg = []
        for line in self.moses_doc_level_result():
            if line == '\n':
                docs.append(('\n'.join(src), '\n'.join(trg)))
                src = []
                trg = []
            else:
                src_line, trg_line = line.rstrip('\n').split('\t')
                src.append(src_line)
                trg.append(trg_line)
        return docs

    def test_moses_doc_level(self):
        result = self.moses_doc_level_result()
        OpusRead(directory='TEST', source='en', target='fr', suppress_prompts=True,
                 root_directory=self.root_directory, write_mode='moses', doc_level=True,
                 write=[os.path.join(self.tempdir1, 'doc_level.en-fr.txt')]).printPairs()
        with open(os.path.join(self.tempdir1, 'doc_level.en-fr.txt')) as doc_out:
            self.assertEqual(doc_out.readlines(), result)
        OpusRead(directory='TEST', source='en', target='fr', suppress_prompts=True,
                 root_directory=self.root_directory, write_mode='moses', doc_level=True,
                 write=[os.path.join(self.tempdir1, 'doc_level.en-fr.txt')], preprocess='raw').printPairs()
        with open(os.path.join(self.tempdir1, 'doc_level.en-fr.txt')) as doc_out:
            self.assertEqual(doc_out.readlines(), result)

    def test_moses_doc_level_two_files(self):
        result = self.moses_doc_level_result()
        en_result = []
        fr_result = []
        for line in result:
            if line == '\n':
                en_result.append('\n')
                fr_result.append('\n')
            else:
                src, trg = line.rstrip('\n').split('\t')
                en_result.append(src + '\n')
                fr_result.append(trg + '\n')
        en_path = os.path.join(self.tempdir1, 'doc_level.en')
        fr_path = os.path.join(self.tempdir1, 'doc_level.fr')
        OpusRead(directory='TEST', source='en', target='fr', suppress_prompts=True,
                 root_directory=self.root_directory, write_mode='moses', doc_level=True,
                 write=[en_path, fr_path]).printPairs()
        with open(en_path) as en_out:
            self.assertEqual(en_out.readlines(), en_result)
        with open(fr_path) as fr_out:
            self.assertEqual(fr_out.readlines(), fr_result)

    def test_moses_doc_level_print(self):
        result = self.moses_doc_level_result()
        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='TEST', source='en', target='fr',
                     suppress_prompts=True, root_directory=self.root_directory,
                     write_mode='moses', doc_level=True).printPairs()
            self.assertEqual(output.getvalue(), ''.join(result))

    def test_jsonl_doc_level(self):
        docs = self.doc_level_docs()
        single_expected = ''.join(
            json.dumps({'src': src, 'tgt': trg}, ensure_ascii=False) + '\n'
            for src, trg in docs)
        en_expected = ''.join(
            json.dumps(src, ensure_ascii=False) + '\n' for src, _ in docs)
        fr_expected = ''.join(
            json.dumps(trg, ensure_ascii=False) + '\n' for _, trg in docs)

        single_path = os.path.join(self.tempdir1, 'doc_level.jsonl')
        OpusRead(directory='TEST', source='en', target='fr', suppress_prompts=True,
                 root_directory=self.root_directory, write_mode='jsonl',
                 doc_level=True, write=[single_path]).printPairs()
        with open(single_path) as doc_out:
            self.assertEqual(doc_out.read(), single_expected)

        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='TEST', source='en', target='fr',
                     suppress_prompts=True, root_directory=self.root_directory,
                     write_mode='jsonl', doc_level=True).printPairs()
            self.assertEqual(output.getvalue(), single_expected)

        en_path = os.path.join(self.tempdir1, 'doc_level.en.jsonl')
        fr_path = os.path.join(self.tempdir1, 'doc_level.fr.jsonl')
        OpusRead(directory='TEST', source='en', target='fr', suppress_prompts=True,
                 root_directory=self.root_directory, write_mode='jsonl',
                 doc_level=True, write=[en_path, fr_path]).printPairs()
        with open(en_path) as en_out:
            self.assertEqual(en_out.read(), en_expected)
        with open(fr_path) as fr_out:
            self.assertEqual(fr_out.read(), fr_expected)

    def test_yield_pairs_doc_level(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr', suppress_prompts=True,
            root_directory=self.root_directory, doc_level=True).yieldPairs())
        self.assertEqual(pairs, self.doc_level_docs())

    def test_yield_pairs_ignores_write_mode(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr', suppress_prompts=True,
            root_directory=self.root_directory, doc_level=True,
            write_mode='moses').yieldPairs())
        self.assertEqual(pairs, self.doc_level_docs())

    def test_yield_pairs_doc_level_maximum(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr', suppress_prompts=True,
            root_directory=self.root_directory, doc_level=True,
            maximum=1).yieldPairs())
        self.assertEqual(pairs, self.doc_level_docs()[:1])

    def test_yield_pairs_doc_level_every_n(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr', suppress_prompts=True,
            root_directory=self.root_directory, doc_level=True,
            maximum=1, every_n=2).yieldPairs())
        self.assertEqual(pairs, self.doc_level_docs()[1:2])

    def test_moses_doc_level_maximum(self):
        result = self.moses_doc_level_result()
        expected = result[:result.index('\n') + 1]
        path = os.path.join(self.tempdir1, 'doc_level_maximum.moses')
        OpusRead(directory='TEST', source='en', target='fr',
                 suppress_prompts=True, root_directory=self.root_directory,
                 write_mode='moses', doc_level=True, maximum=1,
                 write=[path]).printPairs()
        with open(path) as output:
            self.assertEqual(output.readlines(), expected)

    def test_jsonl_output(self):
        src = ('Statement of Government Policy by the Prime Minister , '
               'Mr Ingvar Carlsson , at the Opening of the Swedish Parli'
               'ament on Tuesday , 4 October , 1988 .')
        trg = 'REGERINGSFÖRKLARING .'
        single_path = os.path.join(self.tempdir1, 'output.jsonl')
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write_mode='jsonl', write=[single_path],
                 root_directory=self.root_directory).printPairs()
        with open(single_path) as output:
            self.assertEqual(
                output.readlines(),
                [json.dumps({'src': src, 'tgt': trg},
                            ensure_ascii=False) + '\n'])

        en_path = os.path.join(self.tempdir1, 'output.en.jsonl')
        fr_path = os.path.join(self.tempdir1, 'output.sv.jsonl')
        OpusRead(directory='RF', source='en', target='sv', maximum=1,
                 write_mode='jsonl', write=[en_path, fr_path],
                 root_directory=self.root_directory).printPairs()
        with open(en_path) as output:
            self.assertEqual(output.readlines(),
                             [json.dumps(src, ensure_ascii=False) + '\n'])
        with open(fr_path) as output:
            self.assertEqual(output.readlines(),
                             [json.dumps(trg, ensure_ascii=False) + '\n'])

        with mock.patch('sys.stdout', new=io.StringIO()) as output:
            OpusRead(directory='RF', source='en', target='sv', maximum=1,
                     write_mode='jsonl',
                     root_directory=self.root_directory).printPairs()
            self.assertEqual(
                output.getvalue(),
                json.dumps({'src': src, 'tgt': trg},
                           ensure_ascii=False) + '\n')

    def test_doc_level_empty_alignment_sides(self):
        alignment = os.path.join(self.tempdir1, 'test_files',
                                 'empty_alignment_sides.xml')
        with open(alignment, 'w') as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                    '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                    '<cesAlign version="1.0">\n'
                    '<linkGrp targType="s" fromDoc="en/doc_1.xml.gz" '
                    'toDoc="fr/doc_1.xml.gz">\n'
                    '<link xtargets="s1.1;s1.1" id="SL1" />\n'
                    '<link xtargets=";s1.2" id="SL2" />\n'
                    '<link xtargets="s1.3;" id="SL3" />\n'
                    '<link xtargets="s1.5;s1.5" id="SL4" />\n'
                    '</linkGrp>\n</cesAlign>\n')

        src_sents = [' '.join(f'e{s}.{w}' for w in range(1, 6))
                     for s in range(1, 6)]
        trg_sents = [' '.join(f'f{s}.{w}' for w in range(1, 6))
                     for s in range(1, 6)]
        expected_src = '\n'.join(
            [src_sents[0], '', src_sents[1], src_sents[2], src_sents[3],
             '', '', src_sents[4]])
        expected_trg = '\n'.join(
            [trg_sents[0], trg_sents[1], '', '', '', trg_sents[2],
             trg_sents[3], trg_sents[4]])
        expected_moses = [
            f'{src_sents[0]}\t{trg_sents[0]}\n',
            f'\t{trg_sents[1]}\n',
            f'{src_sents[1]}\t\n',
            f'{src_sents[2]}\t\n',
            f'{src_sents[3]}\t\n',
            f'\t{trg_sents[2]}\n',
            f'\t{trg_sents[3]}\n',
            f'{src_sents[4]}\t{trg_sents[4]}\n',
            '\n']

        moses_path = os.path.join(self.tempdir1, 'doc_level_empty.moses')
        OpusRead(directory='TEST', source='en', target='fr', suppress_prompts=True,
                 root_directory=self.root_directory, preprocess='raw',
                 alignment_file=alignment, write_mode='moses', doc_level=True,
                 write=[moses_path]).printPairs()
        with open(moses_path) as doc_out:
            self.assertEqual(doc_out.readlines(), expected_moses)

        jsonl_path = os.path.join(self.tempdir1, 'doc_level_empty.jsonl')
        OpusRead(directory='TEST', source='en', target='fr', suppress_prompts=True,
                 root_directory=self.root_directory, preprocess='raw',
                 alignment_file=alignment, write_mode='jsonl', doc_level=True,
                 write=[jsonl_path]).printPairs()
        with open(jsonl_path) as doc_out:
            lines = doc_out.readlines()
        self.assertEqual(len(lines), 1)
        doc = json.loads(lines[0])
        self.assertEqual(doc['src'], expected_src)
        self.assertEqual(doc['tgt'], expected_trg)

        en_path = os.path.join(self.tempdir1, 'doc_level_empty.en.jsonl')
        fr_path = os.path.join(self.tempdir1, 'doc_level_empty.fr.jsonl')
        OpusRead(directory='TEST', source='en', target='fr', suppress_prompts=True,
                 root_directory=self.root_directory, preprocess='raw',
                 alignment_file=alignment, write_mode='jsonl', doc_level=True,
                 write=[en_path, fr_path]).printPairs()
        with open(en_path) as en_out:
            self.assertEqual(json.loads(en_out.readline()), expected_src)
        with open(fr_path) as fr_out:
            self.assertEqual(json.loads(fr_out.readline()), expected_trg)

    def test_yield_pairs_xml_maximum(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr',
            root_directory=self.root_directory, maximum=3).yieldPairs())
        self.assertEqual(len(pairs), 3)

    def test_yield_pairs_xml_all_pairs(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr',
            root_directory=self.root_directory).yieldPairs())
        self.assertEqual(len(pairs), 7)
        self.assertEqual(
            pairs[0],
            ('e1.1 e1.2 e1.3 e1.4 e1.5', 'f1.1 f1.2 f1.3 f1.4 f1.5'))
        self.assertEqual(
            pairs[1],
            ('e2.1 e2.2 e2.3 e2.4 e2.5', 'f2.1 f2.2 f2.3 f2.4 f2.5'))
        self.assertEqual(
            pairs[2],
            ('e4.1 e4.2 e4.3 e4.4 e4.5', 'f4.1 f4.2 f4.3 f4.4 f4.5'))
        self.assertEqual(
            pairs[3],
            ('e2.1 e2.2 e2.3 e2.4 e2.5',
             'f2.1 f2.2 f2.3 f2.4 f2.5 f3.1 f3.2 f3.3 f3.4 f3.5'))
        self.assertEqual(
            pairs[4],
            ('e4.1 e4.2 e4.3 e4.4 e4.5 e5.1 e5.2 e5.3 e5.4 e5.5',
             'f4.1 f4.2 f4.3 f4.4 f4.5'))
        self.assertEqual(
            pairs[5],
            ('e1.1 e1.2 e1.3 e1.4 e1.5 e2.1 e2.2 e2.3 e2.4 e2.5',
             'f2.1 f2.2 f2.3 f2.4 f2.5'))
        self.assertEqual(
            pairs[6],
            ('e3.1 e3.2 e3.3 e3.4 e3.5', 'f3.1 f3.2 f3.3 f3.4 f3.5'))

    def test_yield_pairs_raw_basic(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr',
            root_directory=self.root_directory, maximum=1,
            preprocess='raw').yieldPairs())
        self.assertEqual(len(pairs), 1)
        self.assertEqual(
            pairs[0],
            ('e1.1 e1.2 e1.3 e1.4 e1.5', 'f1.1 f1.2 f1.3 f1.4 f1.5'))

    def test_yield_pairs_all_maximum_minus_one(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr',
            root_directory=self.root_directory, maximum=-1).yieldPairs())
        self.assertEqual(len(pairs), 7)

    def test_yield_pairs_switch_langs(self):
        pairs = list(OpusRead(
            directory='TEST', source='fr', target='en',
            root_directory=self.root_directory, maximum=1).yieldPairs())
        self.assertEqual(len(pairs), 1)
        self.assertEqual(
            pairs[0],
            ('f1.1 f1.2 f1.3 f1.4 f1.5', 'e1.1 e1.2 e1.3 e1.4 e1.5'))

    def test_synthetic_flag_passed_to_file_handler(self):
        with mock.patch('opustools.opus_read.OpusFileHandler') as handler, \
             mock.patch('opustools.opus_read.AlignmentParser'):
            OpusRead(directory='Europarl', source='bg', target='mk',
                synthetic=True, alignment_file='dummy', root_directory='ROOT')

        handler.assert_called_once_with(
            '.', 'ROOT/Europarl/latest/xml/bg.zip',
            'ROOT/Europarl/latest/xml/mk.zip', 'Europarl', 'latest', 'xml',
            ['bg', 'mk'], False, True)

    def test_synthetic_raw_sentence_files(self):
        with tempfile.TemporaryDirectory() as tempdir:
            alignment = os.path.join(tempdir, 'SYN', 'latest', 'xml', 'en-fr.xml')
            os.makedirs(os.path.dirname(alignment), exist_ok=True)
            with open(alignment, 'w') as f:
                f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                        '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                        '<cesAlign version="1.0">\n'
                        '<linkGrp targType="s" fromDoc="en/doc.xml.gz" '
                        'toDoc="fr/doc.xml.gz">\n'
                        '<link xtargets="1;1" />\n'
                        '</linkGrp>\n</cesAlign>\n')
            with gzip.open(alignment + '.gz', 'wb') as f:
                with open(alignment, 'rb') as b:
                    f.write(b.read())

            contents = {
                'en': '<s id="1">Hello world</s>',
                'fr': '<s id="1">Bonjour le monde</s>',
            }
            for lang, content in contents.items():
                with zipfile.ZipFile(os.path.join(
                        tempdir, 'SYN_latest_xml_'+lang+'.zip'), 'w') as zf:
                    zf.writestr(
                        'SYN/raw/'+lang+'/doc.xml',
                        '<?xml version="1.0" encoding="utf-8"?>\n'
                        '<document>'+content+'</document>')

            pairs = list(OpusRead(
                directory='SYN', source='en', target='fr', release='latest',
                synthetic=True, download_dir=tempdir,
                alignment_file=alignment + '.gz',
                root_directory=tempdir).yieldPairs())

            self.assertEqual(pairs, [('Hello world', 'Bonjour le monde')])


class TestOpusReadYieldPairsLocal(unittest.TestCase):
    """Tests for yieldPairs using locally generated data (no OPUS API)."""

    @classmethod
    def setUpClass(self):
        self.tempdir = tempfile.mkdtemp()

        os.makedirs(os.path.join(self.tempdir, 'TEST', 'latest', 'xml', 'en'))
        os.makedirs(os.path.join(self.tempdir, 'TEST', 'latest', 'xml', 'fr'))

        en_xml = '''<?xml version="1.0" encoding="utf-8"?>
            <text><p id="1"><s id="s1">
            <w id="w1">Hello</w>
            <w id="w2">world</w>
            </s><s id="s2">
            <w id="w3">Good</w>
            <w id="w4">morning</w>
            </s></p></text>'''
        fr_xml = '''<?xml version="1.0" encoding="utf-8"?>
            <text><p id="1"><s id="s1">
            <w id="w1">Bonjour</w>
            <w id="w2">le</w>
            <w id="w3">monde</w>
            </s><s id="s2">
            <w id="w4">Bon</w>
            <w id="w5">matin</w>
            </s></p></text>'''

        for lang, content in [('en', en_xml), ('fr', fr_xml)]:
            with open(os.path.join(
                    self.tempdir, 'TEST', 'latest', 'xml', lang, 'doc1.xml'), 'w') as f:
                f.write(content)

        with zipfile.ZipFile(os.path.join(
                self.tempdir, 'TEST', 'latest', 'xml', 'en.zip'), 'w') as zf:
            zf.write(os.path.join(self.tempdir, 'TEST', 'latest', 'xml', 'en', 'doc1.xml'),
                     arcname='TEST/xml/en/doc1.xml')
        with zipfile.ZipFile(os.path.join(
                self.tempdir, 'TEST', 'latest', 'xml', 'fr.zip'), 'w') as zf:
            zf.write(os.path.join(self.tempdir, 'TEST', 'latest', 'xml', 'fr', 'doc1.xml'),
                     arcname='TEST/xml/fr/doc1.xml')

        align_xml = '''<?xml version="1.0" encoding="utf-8"?>
            <!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">
            <cesAlign version="1.0">
            <linkGrp targType="s" fromDoc="en/doc1.xml.gz" toDoc="fr/doc1.xml.gz">
            <link xtargets="s1;s1" id="SL1"/>
            <link xtargets="s2;s2" id="SL2"/>
            </linkGrp>
            </cesAlign>'''

        align_path = os.path.join(self.tempdir, 'TEST', 'latest', 'xml', 'en-fr.xml')
        with open(align_path, 'w') as f:
            f.write(align_xml)
        with gzip.open(align_path + '.gz', 'wb') as f:
            with open(align_path, 'rb') as b:
                f.write(b.read())

    @classmethod
    def tearDownClass(self):
        shutil.rmtree(self.tempdir)

    def test_yield_pairs_basic(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr',
            root_directory=self.tempdir).yieldPairs())
        self.assertEqual(len(pairs), 2)
        self.assertEqual(pairs[0], ('Hello world', 'Bonjour le monde'))
        self.assertEqual(pairs[1], ('Good morning', 'Bon matin'))

    def test_yield_pairs_maximum_1(self):
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr',
            root_directory=self.tempdir, maximum=1).yieldPairs())
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0], ('Hello world', 'Bonjour le monde'))

    def test_yield_pairs_closes_on_partial_consumption(self):
        reader = OpusRead(directory='TEST', source='en', target='fr',
                          root_directory=self.tempdir)
        with mock.patch.object(
                reader.alignmentParser.bp, 'close_document') as close_doc, \
             mock.patch.object(
                reader.of_handler, 'close_zipfiles') as close_zipfiles:
            pairs = reader.yieldPairs()
            self.assertEqual(next(pairs), ('Hello world', 'Bonjour le monde'))
            pairs.close()
        close_doc.assert_called_once_with()
        close_zipfiles.assert_called_once_with()

    def test_doc_level_moses_preprocessing_warns(self):
        with self.assertLogs('opustools.opus_read', level='WARNING') as logs:
            OpusRead(directory='TEST', source='en', target='fr',
                     root_directory=self.tempdir, preprocess='moses',
                     doc_level=True, suppress_prompts=True)
        self.assertIn('doc_level is not supported',
                      '\n'.join(logs.output))

    def test_doc_level_preserves_trailing_blank_row(self):
        alignment = os.path.join(
            self.tempdir, 'TEST', 'latest', 'xml', 'trailing_blank.xml')
        with open(alignment, 'w') as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                    '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                    '<cesAlign version="1.0">\n'
                    '<linkGrp targType="s" fromDoc="en/doc1.xml.gz" '
                    'toDoc="fr/doc1.xml.gz">\n'
                    '<link xtargets="s1 s2;s1" />\n'
                    '<link xtargets=";s2" />\n'
                    '</linkGrp>\n</cesAlign>\n')
        expected = ('Hello world Good morning\n',
                    'Bonjour le monde\nBon matin')
        pairs = list(OpusRead(
            directory='TEST', source='en', target='fr',
            root_directory=self.tempdir, alignment_file=alignment,
            doc_level=True).yieldPairs())
        self.assertEqual(pairs, [expected])

        output_path = os.path.join(self.tempdir, 'trailing_blank.jsonl')
        OpusRead(directory='TEST', source='en', target='fr',
                 root_directory=self.tempdir, alignment_file=alignment,
                 write_mode='jsonl', doc_level=True,
                 write=[output_path]).printPairs()
        with open(output_path) as output:
            self.assertEqual(
                json.loads(output.read()),
                {'src': expected[0], 'tgt': expected[1]})

    def test_doc_level_skips_malformed_links(self):
        alignment = os.path.join(
            self.tempdir, 'TEST', 'latest', 'xml', 'malformed.xml')
        with open(alignment, 'w') as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                    '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                    '<cesAlign version="1.0">\n'
                    '<linkGrp targType="s" fromDoc="en/doc1.xml.gz" '
                    'toDoc="fr/doc1.xml.gz">\n'
                    '<link xtargets="s1;s1" />\n'
                    '<link xtargets="missing;s2" />\n'
                    '<link xtargets="s2;missing" />\n'
                    '<link xtargets="s2;s2" />\n'
                    '</linkGrp>\n</cesAlign>\n')
        with self.assertLogs('opustools.opus_read', level='WARNING') as logs:
            pairs = list(OpusRead(
                directory='TEST', source='en', target='fr',
                root_directory=self.tempdir, alignment_file=alignment,
                doc_level=True).yieldPairs())
        self.assertEqual(
            pairs,
            [('Hello world\nGood morning', 'Bonjour le monde\nBon matin')])
        warnings = '\n'.join(logs.output)
        self.assertIn("source ID 'missing'", warnings)
        self.assertIn("target ID 'missing'", warnings)

    def test_doc_level_write_ids(self):
        alignment = os.path.join(
            self.tempdir, 'TEST', 'latest', 'xml', 'doc_level_ids.xml')
        with open(alignment, 'w') as f:
            f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                    '<!DOCTYPE cesAlign PUBLIC "-//CES//DTD XML cesAlign//EN" "">\n'
                    '<cesAlign version="1.0">\n'
                    '<linkGrp targType="s" fromDoc="en/doc1.xml.gz" '
                    'toDoc="fr/doc1.xml.gz">\n'
                    '<link xtargets="s2;s2" id="SL1" certainty="0.9" />\n'
                    '</linkGrp>\n</cesAlign>\n')
        output_path = os.path.join(self.tempdir, 'doc_level_ids.moses')
        ids_path = os.path.join(self.tempdir, 'doc_level_ids.tsv')
        OpusRead(directory='TEST', source='en', target='fr',
                 root_directory=self.tempdir, alignment_file=alignment,
                 write_mode='moses', doc_level=True, write=[output_path],
                 write_ids=ids_path, attribute='certainty').printPairs()
        with open(output_path) as output:
            self.assertEqual(output.readlines(), [
                'Hello world\t\n',
                '\tBonjour le monde\n',
                'Good morning\tBon matin\n',
                '\n'])
        with open(ids_path) as ids:
            self.assertEqual(ids.read(),
                             'en/doc1.xml.gz\tfr/doc1.xml.gz\ts2\ts2\t0.9\n')


if __name__ == '__main__':
    unittest.main()
