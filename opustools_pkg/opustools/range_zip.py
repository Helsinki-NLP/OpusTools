import gzip
import io
import re
import urllib.error
import urllib.request
import zipfile


class RangeNotSupportedError(OSError):
    """Raised when an HTTP server cannot provide byte-range reads."""


class GzipTextHTTPStream:
    """Iterate over a remote gzip file and close both gzip and HTTP streams."""

    def __init__(self, url, timeout=120, display_name=None):
        self.name = url
        self.display_name = display_name or url
        self.response = urllib.request.urlopen(url, timeout=timeout)
        self.gz_file = gzip.GzipFile(fileobj=self.response, mode='rb')
        self.text_file = io.TextIOWrapper(self.gz_file, encoding='utf-8')

    def __iter__(self):
        return self

    def __next__(self):
        return next(self.text_file)

    def seekable(self):
        return False

    def close(self):
        try:
            self.text_file.close()
        finally:
            self.response.close()


class HTTPRangeFile(io.RawIOBase):
    """A seekable read-only file backed by HTTP byte-range requests."""

    def __init__(self, url, retries=3, timeout=120):
        super().__init__()
        self.url = url
        self.retries = retries
        self.timeout = timeout
        self.pos = 0
        self.name = url
        self.size = self._get_size()
        if self.size <= 0:
            raise RangeNotSupportedError(f"Invalid content length for {url}")
        self._request_range(0, 0)

    def _get_size(self):
        request = urllib.request.Request(
            self.url, method='HEAD', headers={'Accept-Encoding': 'identity'})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                content_length = response.headers.get('Content-Length')
                if content_length:
                    return int(content_length)
        except urllib.error.HTTPError as error:
            if error.code not in (405, 501):
                raise

        _, total = self._request_range(0, 0, expected_total=None)
        return total

    def _request_range(self, start, end, expected_total=None):
        request = urllib.request.Request(
            self.url,
            headers={
                'Accept-Encoding': 'identity',
                'Range': f'bytes={start}-{end}',
            })
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    if response.getcode() != 206:
                        raise RangeNotSupportedError(
                            f"Server did not honor byte range for {self.url}")
                    content_range = response.headers.get('Content-Range', '')
                    match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', content_range)
                    if not match:
                        raise RangeNotSupportedError(
                            f"Invalid Content-Range for {self.url}: {content_range!r}")
                    actual_start, actual_end, total = map(int, match.groups())
                    if expected_total is not None and total != expected_total:
                        raise RangeNotSupportedError(
                            f"Unexpected Content-Range for {self.url}: {content_range!r}")
                    range_matches = actual_start == start and actual_end == end
                    if not range_matches:
                        content_length = response.headers.get('Content-Length')
                        static_large_object = response.headers.get(
                            'X-Object-Meta-Static-Large-Object', '').lower() == 'true'
                        try:
                            content_length = int(content_length)
                        except (TypeError, ValueError):
                            content_length = -1
                        # Allas RGW can report byte 0 for a valid SLO range.
                        misreported_allas_range = (
                            static_large_object and actual_start == 0 and
                            actual_end == end and
                            content_length == end - start + 1)
                        if not misreported_allas_range:
                            raise RangeNotSupportedError(
                                f"Unexpected Content-Range for {self.url}: "
                                f"{content_range!r}")
                    expected_size = end - start + 1
                    data = response.read(expected_size + 1)
                    if len(data) != expected_size:
                        raise OSError(f"Incomplete byte range received from {self.url}")
                    return data, total
            except RangeNotSupportedError:
                raise
            except OSError:
                if attempt + 1 == self.retries:
                    raise
        raise OSError(f"Unable to read a byte range from {self.url}")

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            position = offset
        elif whence == io.SEEK_CUR:
            position = self.pos + offset
        elif whence == io.SEEK_END:
            position = self.size + offset
        else:
            raise ValueError(f"Invalid whence value: {whence}")
        if position < 0:
            raise ValueError("Negative seek position")
        self.pos = position
        return self.pos

    def readinto(self, buffer):
        if self.closed:
            raise ValueError("I/O operation on closed file")
        size = min(len(buffer), self.size - self.pos)
        if size <= 0:
            return 0
        data, _ = self._request_range(
            self.pos, self.pos + size - 1, expected_total=self.size)
        buffer[:size] = data
        self.pos += size
        return size


def open_range_zip(url, buffer_size=1 << 20):
    """Open a ZIP at an HTTP URL and return it with its backing stream."""
    stream = io.BufferedReader(HTTPRangeFile(url), buffer_size=buffer_size)
    try:
        archive = zipfile.ZipFile(stream, 'r')
        supported_compressions = {
            zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED,
            zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA,
        }
        for info in archive.infolist():
            if info.compress_type not in supported_compressions:
                raise RangeNotSupportedError(
                    f"Unsupported ZIP compression method {info.compress_type}")
    except Exception as error:
        stream.close()
        if isinstance(error, zipfile.BadZipFile):
            context = error.__context__
            while context is not None:
                if isinstance(context, RangeNotSupportedError):
                    raise context from error
                context = context.__context__
        raise
    return archive, stream
