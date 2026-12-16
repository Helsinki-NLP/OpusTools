import contextlib
import io
import gzip
import os
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from opustools.opus_file_handler import OpusFileHandler
from opustools.parse.alignment_parser import AlignmentParser
from opustools.parse.sentence_parser import SentenceParser
from opustools.range_zip import (
    GzipTextHTTPStream, HTTPRangeFile, RangeNotSupportedError, open_range_zip)


class RangeZipHandler(BaseHTTPRequestHandler):
    archive_data = b''
    supports_ranges = True
    static_large_object = False
    requested_bytes = 0

    def do_HEAD(self):
        self.send_response(200)
        self.send_header('Content-Length', str(len(self.archive_data)))
        self.end_headers()

    def do_GET(self):
        header = self.headers.get('Range')
        if not self.supports_ranges or not header:
            data = self.archive_data
            self.send_response(200)
        else:
            start, end = map(int, header.removeprefix('bytes=').split('-'))
            data = self.archive_data[start:end + 1]
            self.send_response(206)
            if type(self).static_large_object and start > 0:
                self.send_header(
                    'Content-Range',
                    f'bytes 0-{start + len(data) - 1}/{len(self.archive_data)}')
                self.send_header('X-Object-Meta-Static-Large-Object', 'True')
            else:
                self.send_header(
                    'Content-Range',
                    f'bytes {start}-{start + len(data) - 1}/{len(self.archive_data)}')
            type(self).requested_bytes += len(data)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, _format, *_args):
        pass


class TestRangeZip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as zf:
            for number in range(30):
                zf.writestr(f'docs/{number}.xml', f'<doc>{number}</doc>' * 1000)
            zf.writestr('RF/xml/en/a.xml', '<doc>source</doc>')
            zf.writestr('RF/xml/sv/a.xml', '<doc>target</doc>')
            zf.writestr('SYN/raw/en/a.xml', '<doc>source</doc>')
            zf.writestr('SYN/raw/fi/a.xml', '<doc>target</doc>')
        RangeZipHandler.archive_data = archive.getvalue()
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), RangeZipHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}/archive.zip'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_reads_selected_zip_member_with_ranges(self):
        RangeZipHandler.requested_bytes = 0
        archive, stream = open_range_zip(self.url, buffer_size=128)
        try:
            self.assertEqual(archive.read('docs/7.xml'), b'<doc>7</doc>' * 1000)
        finally:
            archive.close()
            stream.close()

        self.assertLess(RangeZipHandler.requested_bytes,
                        len(RangeZipHandler.archive_data))

    def test_reads_allas_static_large_object_with_misreported_range(self):
        RangeZipHandler.static_large_object = True
        RangeZipHandler.requested_bytes = 0
        try:
            archive, stream = open_range_zip(self.url, buffer_size=128)
            try:
                self.assertEqual(
                    archive.read('docs/7.xml'), b'<doc>7</doc>' * 1000)
            finally:
                archive.close()
                stream.close()
        finally:
            RangeZipHandler.static_large_object = False

        self.assertLess(RangeZipHandler.requested_bytes,
                        len(RangeZipHandler.archive_data))

    def test_preserves_range_error_during_zip_initialization(self):
        with mock.patch.object(HTTPRangeFile, '_request_range') as request_range:
            request_range.side_effect = [
                (b'\x00', len(RangeZipHandler.archive_data)),
                RangeNotSupportedError('range rejected'),
            ]
            with self.assertRaises(RangeNotSupportedError):
                open_range_zip(self.url)

    def test_rejects_server_that_ignores_range(self):
        RangeZipHandler.supports_ranges = False
        try:
            with self.assertRaises(RangeNotSupportedError):
                open_range_zip(self.url)
        finally:
            RangeZipHandler.supports_ranges = True

    def test_streams_gzip_text_over_http(self):
        original_data = RangeZipHandler.archive_data
        RangeZipHandler.archive_data = gzip.compress(b'<root>\n<item />\n</root>\n')
        try:
            stream = GzipTextHTTPStream(self.url)
            try:
                self.assertEqual(list(stream), ['<root>\n', '<item />\n',
                                                '</root>\n'])
            finally:
                stream.close()
        finally:
            RangeZipHandler.archive_data = original_data

    def test_alignment_parser_accepts_streaming_gzip(self):
        original_data = RangeZipHandler.archive_data
        alignment = (
            '<cesAlign>\n'
            '<linkGrp fromDoc="en/a.xml.gz" toDoc="sv/a.xml.gz">\n'
            '<link xtargets="s1;s1" />\n'
            '</linkGrp>\n'
            '</cesAlign>\n')
        RangeZipHandler.archive_data = gzip.compress(alignment.encode('utf-8'))
        parser = None
        try:
            parser = AlignmentParser(GzipTextHTTPStream(
                self.url, display_name='OpenSubtitles/latest/xml/en-fi.xml.gz'))
            progress = io.StringIO()
            with contextlib.redirect_stderr(progress):
                links = parser.collect_links(verbose=True)
            self.assertEqual(links[0], [('s1', 's1')])
            self.assertEqual(links[4:6], ('en/a.xml.gz', 'sv/a.xml.gz'))
            self.assertIn('OpenSubtitles/latest/xml/en-fi.xml.gz', progress.getvalue())
            self.assertIn('Parsing stream', progress.getvalue())
            self.assertNotIn('0 characters', progress.getvalue())
            self.assertNotIn('%', progress.getvalue())
        finally:
            if parser is not None:
                parser.bp.close_document()
            RangeZipHandler.archive_data = original_data

    def test_sentence_parser_reports_logical_document_name(self):
        sentence_xml = ''.join(
            f'<s id="s{index}"><w>{"x" * 32}</w></s>\n'
            for index in range(500))
        document = io.StringIO(f'<cesDoc>\n{sentence_xml}</cesDoc>\n')
        document.display_name = 'OpenSubtitles/xml/en/123.xml'
        parser = SentenceParser(document, preprocessing='xml')
        progress = io.StringIO()
        with contextlib.redirect_stderr(progress):
            parser.store_sentences({'s499'}, -1, verbose=True)

        self.assertIn('OpenSubtitles/xml/en/123.xml', progress.getvalue())
        self.assertNotIn('<stream>', progress.getvalue())
        self.assertGreater(progress.getvalue().count('%'), 2)

    def test_handler_opens_remote_language_zips_and_caches_members(self):
        RangeZipHandler.requested_bytes = 0
        handler = OpusFileHandler(
            '.', None, None, 'RF', 'v1', 'xml', ['en', 'sv'], True)
        handler._resources = [
            {'source': 'en', 'target': '', 'preprocessing': 'xml',
             'url': self.url},
            {'source': 'sv', 'target': '', 'preprocessing': 'xml',
             'url': self.url},
        ]
        try:
            with handler.open_sentence_file('en/a.xml.gz', 'src') as source:
                self.assertEqual(source.read(), '<doc>source</doc>')
                self.assertEqual(source.display_name, 'RF/xml/en/a.xml')
            with handler.open_sentence_file('sv/a.xml.gz', 'trg') as target:
                self.assertEqual(target.read(), '<doc>target</doc>')
                self.assertEqual(target.display_name, 'RF/xml/sv/a.xml')
            bytes_after_first_read = RangeZipHandler.requested_bytes
            with handler.open_sentence_file('en/a.xml.gz', 'src') as source:
                self.assertEqual(source.read(), '<doc>source</doc>')
            self.assertEqual(RangeZipHandler.requested_bytes, bytes_after_first_read)
        finally:
            handler.close_zipfiles()

    def test_handler_uses_ranges_for_synthetic_raw_archives(self):
        handler = OpusFileHandler(
            '.', None, None, 'SYN', 'v1syn', 'xml', ['en', 'fi'], True,
            synthetic=True)
        handler._resources = [
            {'source': 'en', 'target': '', 'preprocessing': 'raw',
             'url': self.url},
            {'source': 'fi', 'target': '', 'preprocessing': 'raw',
             'url': self.url},
        ]
        self.assertTrue(handler.range_downloads)
        try:
            with handler.open_sentence_file('en/a.xml.gz', 'src') as source:
                self.assertEqual(source.read(), '<doc>source</doc>')
            with handler.open_sentence_file('fi/a.xml.gz', 'trg') as target:
                self.assertEqual(target.read(), '<doc>target</doc>')
        finally:
            handler.close_zipfiles()

    def test_handler_falls_back_to_full_zip_download(self):
        RangeZipHandler.supports_ranges = False
        try:
            with tempfile.TemporaryDirectory() as download_dir:
                handler = OpusFileHandler(
                    download_dir, None, None, 'RF', 'v1', 'xml',
                    ['en', 'sv'], True)
                handler._resources = [
                    {'source': 'en', 'target': '', 'preprocessing': 'xml',
                     'url': self.url},
                    {'source': 'sv', 'target': '', 'preprocessing': 'xml',
                     'url': self.url},
                ]

                def download(resources):
                    for resource in resources:
                        filename = os.path.join(
                            download_dir,
                            f"RF_v1_xml_{resource['source']}.zip")
                        with open(filename, 'wb') as archive_file:
                            archive_file.write(RangeZipHandler.archive_data)

                handler._download_resources = download
                try:
                    with handler.open_sentence_file('en/a.xml.gz', 'src') as source:
                        self.assertEqual(source.read(), b'<doc>source</doc>')
                finally:
                    handler.close_zipfiles()
        finally:
            RangeZipHandler.supports_ranges = True


if __name__ == '__main__':
    unittest.main()
