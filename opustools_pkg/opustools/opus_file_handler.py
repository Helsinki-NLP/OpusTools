import os
import hashlib
import shutil
import sys
import tempfile
import zipfile

from .util import file_open
from .opus_get import OpusGet
from .range_zip import (
    GzipTextHTTPStream, RangeNotSupportedError, open_range_zip)

class OpusFileHandler:

    def __init__(self, download_dir, source_zip, target_zip, directory,
            release, preprocess, fromto, suppress_prompts, synthetic=False,
            range_downloads=True):

        self.directory = directory
        self.release = release
        self.preprocess = preprocess
        self.fromto = fromto
        self.synthetic = synthetic
        self.range_downloads = range_downloads
        self.sentence_preprocess = 'raw' if synthetic else preprocess

        self.suppress_prompts = suppress_prompts

        self.download_dir = download_dir

        self.src_zip_name = source_zip
        self.trg_zip_name = target_zip

        self.zip_opened = False
        self.src_zip = None
        self.trg_zip = None
        self._opus_get = None
        self._resources = None
        self._range_streams = []
        self._range_zip_directions = set()
        self._range_cache = None

    def _get_opus_get(self):
        if self._opus_get is None:
            self._opus_get = OpusGet(
                source=self.fromto[0], target=self.fromto[1],
                directory=self.directory, release=self.release,
                preprocess=self.preprocess, download_dir=self.download_dir,
                suppress_prompts=self.suppress_prompts,
                synthetic=self.synthetic)
        return self._opus_get

    def _get_resources(self):
        if self._resources is None:
            self._resources, _ = self._get_opus_get().get_corpora_data()
        return self._resources

    def _find_alignment_resource(self):
        for resource in self._get_resources():
            if (resource['source'] == self.fromto[0] and
                    resource['target'] == self.fromto[1] and
                    resource['preprocessing'] == 'xml'):
                return resource
        return None

    def _find_language_resource(self, language):
        preprocessing = 'raw' if self.synthetic else self.preprocess
        for resource in self._get_resources():
            if (resource['source'] == language and resource['target'] == '' and
                    resource['preprocessing'] == preprocessing):
                return resource
        return None

    def _download_resources(self, resources):
        if not resources:
            return
        opus_get = self._get_opus_get()
        total_size = sum(resource['size'] for resource in resources)
        opus_get.print_files(resources, opus_get.format_size(total_size))
        opus_get.download(resources, opus_get.format_size(total_size))

    def _open_remote_alignment(self):
        resource = self._find_alignment_resource()
        if resource is None:
            return None
        opus_get = self._get_opus_get()
        opus_get.print_files([resource], opus_get.format_size(resource['size']))
        if not self.suppress_prompts:
            answer = input(
                'Reading the alignment file from OPUS. Continue? (y/n) ')
            if answer not in ('y', ''):
                raise RuntimeError('OPUS alignment read cancelled')
        alignment_name = (
            f'{self.directory}/{self.release}/xml/'
            f'{self.fromto[0]}-{self.fromto[1]}.xml.gz')
        return GzipTextHTTPStream(
            resource['url'], display_name=alignment_name)

    def _local_zip_name(self, language, configured_name):
        if configured_name and os.path.isfile(configured_name):
            return configured_name
        local_name = os.path.join(
            self.download_dir,
            f'{self.directory}_{self.release}_{self.preprocess}_{language}.zip')
        if os.path.isfile(local_name):
            return local_name
        return None

    def _open_zip(self, path_or_url, direction):
        if path_or_url.startswith(('http://', 'https://')):
            archive, stream = open_range_zip(path_or_url)
            self._range_streams.append(stream)
            self._range_zip_directions.add(direction)
            return archive
        return zipfile.ZipFile(path_or_url, 'r')

    def _cache_remote_member(self, archive, member_name, direction):
        if self._range_cache is None:
            self._range_cache = tempfile.TemporaryDirectory(
                prefix='opustools_range_')
        key = hashlib.sha256(
            f'{direction}\0{member_name}'.encode('utf-8')).hexdigest()
        cached_path = os.path.join(self._range_cache.name, key + '.xml')
        if not os.path.isfile(cached_path):
            with archive.open(member_name, 'r') as member:
                with open(cached_path, 'wb') as cached:
                    shutil.copyfileobj(member, cached, length=1 << 20)
        document = file_open(cached_path)
        document.display_name = member_name
        return document

    def download_files(self):
        print('The following files are available for downloading:\n')
        arguments = {'source': self.fromto[0],
                'target': self.fromto[1], 'directory': self.directory,
                'release': self.release, 'preprocess': self.preprocess,
                'download_dir': self.download_dir, 'list_resources': True,
                'synthetic': self.synthetic}
        og = OpusGet(**arguments)
        og.get_files()
        arguments['list_resources'] = False
        if self.suppress_prompts:
            arguments['suppress_prompts'] = True
        og = OpusGet(**arguments)
        og.get_files()

    def open_moses_files(self, outpath=None):
        moses_zip_name = os.path.join(self.download_dir, f'{self.directory}_{self.release}_moses_'
                f'{self.fromto[0]}-{self.fromto[1]}.txt.zip')
        if not os.path.isfile(moses_zip_name):
            self.download_files()
        moses_zip = zipfile.ZipFile(moses_zip_name, 'r')
        ret_file_names = []
        for fn in moses_zip.filelist:
            if fn.filename.split('.')[-1] in self.fromto:
                moses_zip.extract(fn.filename, path=outpath)
                ret_file_names.append(fn.filename)
        moses_zip.close()
        return sorted(ret_file_names)

    def open_alignment_file(self, align_name):
        """Open alignment file. Look first for specified file, then
        look for pre-downloaded local file, and finally, download
        missing files"""

        local_align_name = os.path.join(self.download_dir,
                self.directory+'_'+ self.release+'_xml_'+self.fromto[0]+'-'+
                self.fromto[1]+'.xml.gz')

        if os.path.isfile(align_name):
            alignment = file_open(align_name, mode='r', encoding='utf-8')
        elif os.path.isfile(local_align_name):
            alignment = file_open(local_align_name, mode='r', encoding='utf-8')
        else:
            print('No alignment file "{default}" or "{downloaded}" found'.format(
                default=align_name, downloaded=local_align_name))
            if self.range_downloads:
                alignment = self._open_remote_alignment()
                if alignment is not None:
                    return alignment
                self.download_files()
            else:
                self.download_files()
            if os.path.isfile(local_align_name):
                alignment = file_open(
                    local_align_name, mode='r', encoding='utf-8')
            else:
                raise FileNotFoundError('No alignment file "{default}" or'
                        ' "{downloaded}" found'.format(
                        default=align_name, downloaded=local_align_name))

        return alignment

    def open_specific_zips(self, src_zip_name, trg_zip_name):
        src_zip = zipfile.ZipFile(src_zip_name, 'r')
        trg_zip = zipfile.ZipFile(trg_zip_name, 'r')
        return src_zip, trg_zip

    def open_zipfiles(self):
        """Open zip files. Look first for specified zip files, then
        look for pre-downloaded local files, and finally, download
        missing files"""

        local_src_name = self._local_zip_name(
            self.fromto[0], self.src_zip_name)
        local_trg_name = self._local_zip_name(
            self.fromto[1], self.trg_zip_name)

        if self.range_downloads and (local_src_name is None or
                                     local_trg_name is None):
            missing = []
            urls = []
            for language, local_name in (
                    (self.fromto[0], local_src_name),
                    (self.fromto[1], local_trg_name)):
                if local_name:
                    urls.append(local_name)
                    continue
                resource = self._find_language_resource(language)
                if resource is None:
                    self.download_files()
                    local_src_name = self._local_zip_name(
                        self.fromto[0], self.src_zip_name)
                    local_trg_name = self._local_zip_name(
                        self.fromto[1], self.trg_zip_name)
                    break
                missing.append(resource)
                urls.append(resource['url'])
            if len(urls) == 2:
                try:
                    self.src_zip = self._open_zip(urls[0], 'src')
                    self.trg_zip = self._open_zip(urls[1], 'trg')
                except RangeNotSupportedError:
                    self.close_zipfiles()
                    self._download_resources(missing)
                    local_src_name = self._local_zip_name(
                        self.fromto[0], self.src_zip_name)
                    local_trg_name = self._local_zip_name(
                        self.fromto[1], self.trg_zip_name)
                else:
                    self.zip_opened = True
                    return

        if local_src_name and local_trg_name:
            self.src_zip = zipfile.ZipFile(local_src_name, 'r')
            self.trg_zip = zipfile.ZipFile(local_trg_name, 'r')
        else:
            print('No zip files found.')
            self.download_files()
            local_src_name = self._local_zip_name(
                self.fromto[0], self.src_zip_name)
            local_trg_name = self._local_zip_name(
                self.fromto[1], self.trg_zip_name)
            if not local_src_name or not local_trg_name:
                raise FileNotFoundError('No zip files "{}" and "{}" OR'
                        ' "{}" and "{}" found'.format(
                        self.src_zip_name, self.trg_zip_name,
                        os.path.join(self.download_dir, self.fromto[0]+'.zip'),
                        os.path.join(self.download_dir, self.fromto[1]+'.zip')))
            self.src_zip = zipfile.ZipFile(local_src_name, 'r')
            self.trg_zip = zipfile.ZipFile(local_trg_name, 'r')

        self.zip_opened = True

    def open_sentence_file(self, doc_name, direction):
        local_doc = os.path.join(self.download_dir, doc_name)
        try:
            return file_open(local_doc)
        except FileNotFoundError:
            pass

        if not self.zip_opened:
            self.open_zipfiles()

        #In OPUS, directory and preprocessing information need to be added and
        #the ".gz" ending needs to be removed.
        zip_preprocess = 'raw' if self.synthetic else self.preprocess
        opus_doc_name = self.directory+'/'+zip_preprocess+'/'+doc_name[:-3]

        archive, zip_name = (self.src_zip, self.src_zip_name) \
            if direction == 'src' else (self.trg_zip, self.trg_zip_name)
        try:
            archive.getinfo(opus_doc_name)
            member_name = opus_doc_name
        except KeyError:
            member_name = doc_name
        try:
            if direction in self._range_zip_directions:
                return self._cache_remote_member(
                    archive, member_name, direction)
            return archive.open(member_name, 'r')
        except KeyError as e:
            raise KeyError(e.args[0]+" '"+zip_name+"'")

    def close_zipfiles(self):
        if self.src_zip is not None:
            self.src_zip.close()
            self.src_zip = None
        if self.trg_zip is not None:
            self.trg_zip.close()
            self.trg_zip = None
        self.zip_opened = False
        for stream in self._range_streams:
            stream.close()
        self._range_streams = []
        self._range_zip_directions.clear()
        if self._range_cache is not None:
            self._range_cache.cleanup()
            self._range_cache = None
