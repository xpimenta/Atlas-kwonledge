"""Read-only input bindings and private execution journal on an authorized root."""

from contextlib import ExitStack, contextmanager
import fcntl
import os
import stat
from uuid import uuid4

from ..research.execution import validate_for_publication
from ..research.persistence import (
    _open_directory, _open_root, _reject_alias, _trusted_directory, _verify_chain, publish_bytes,
)
from .contract import (
    MAX_CATALOG_BYTES, artifact_path, check_path, decode, encode, require, sha,
    validate_assignment, validate_type,
)


@contextmanager
def open_workspace_file(root, path, *, sync=False):
    check_path(path)
    parents = path.split("/")
    filename = parents.pop()
    with ExitStack() as stack:
        directory = _open_root(stack, root)
        device = os.fstat(directory).st_dev
        _trusted_directory(directory, device)
        chain = [directory]
        for part in parents:
            _reject_alias(directory, part, allow_exact=True)
            directory = _open_directory(stack, part, directory)
            _trusted_directory(directory, device)
            chain.append(directory)
        _reject_alias(directory, filename, allow_exact=True)
        fd = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                    or info.st_mode & 0o022 or info.st_dev != device):
                raise PermissionError("Untrusted workspace file")
            _verify_chain(root, parents, chain)
            yield stream
            if sync:
                os.fsync(stream.fileno())
                for parent in reversed(chain):
                    os.fsync(parent)
            _verify_chain(root, parents, chain)
            if not os.path.samestat(info, os.stat(filename, dir_fd=directory, follow_symlinks=False)):
                raise OSError("Workspace file changed during read")


def read_workspace(root, path, maximum):
    with open_workspace_file(root, path) as stream:
        require(os.fstat(stream.fileno()).st_size <= maximum, "E_FILE_SIZE")
        data = stream.read(maximum + 1)
        require(len(data) <= maximum, "E_FILE_SIZE")
        return data


def load_sources(root, assignment, originals):
    validate_assignment(assignment)
    expected_paths = {selection["catalog_path"] for selection in assignment["sources"]}
    require(isinstance(originals, dict) and set(originals) == expected_paths, "E_ORIGINAL_ASSIGNMENT")
    bindings, catalogs = [], {}
    for path in sorted(expected_paths):
        data = read_workspace(root, path, MAX_CATALOG_BYTES)
        catalog = decode(data, MAX_CATALOG_BYTES)
        require(isinstance(catalog, dict) and catalog.get("schema_version") == "1.1.0", "E_CATALOG_VERSION")
        original = originals[path]
        validate_for_publication(catalog, original)
        require(catalog["artifact_path"] == path, "E_CATALOG_PATH")
        require(original["learning_objective"] == assignment["learning_objective"], "E_OBJECTIVE")
        bindings.append({"catalog_path": path, "assignment_sha256": sha(encode(original)),
                         "research_assignment_id": original["assignment_id"]})
        catalogs[path] = (catalog, sha(data), {row["source_id"]: row for row in catalog["sources"]})

    rows = []
    for selection in assignment["sources"]:
        catalog, digest, indexed = catalogs[selection["catalog_path"]]
        require(selection["catalog_sha256"] == digest, "E_CATALOG_DIGEST")
        require(selection["discovery_execution_id"] == catalog["execution_id"] and
                selection["source_id"] in indexed, "E_CATALOG_OCCURRENCE")
        rows.append(indexed[selection["source_id"]])
    return rows, bindings


class Journal:
    def __init__(self, root, assignment_id, execution_id):
        self.root = root
        self.output = artifact_path(assignment_id, execution_id)
        self.directory = f"runtime/extraction/assignment-{assignment_id}/{execution_id}"

    def write(self, name, data):
        publish_bytes(self.root, self.directory + "/" + name, data)

    def read(self, name, maximum=2097152):
        return read_workspace(self.root, self.directory + "/" + name, maximum)

    @contextmanager
    def lock(self):
        with open_workspace_file(self.root, self.directory + "/owner.lock") as stream:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
            yield stream

    @contextmanager
    def directory_fd(self):
        with ExitStack() as stack:
            fd = _open_root(stack, self.root)
            device = os.fstat(fd).st_dev
            parents = self.directory.split("/")
            chain = [fd]
            for name in parents:
                _trusted_directory(fd, device)
                _reject_alias(fd, name, allow_exact=True)
                fd = _open_directory(stack, name, fd)
                chain.append(fd)
            _trusted_directory(fd, device)
            _verify_chain(self.root, parents, chain)
            yield fd
            _verify_chain(self.root, parents, chain)

    def inventory(self):
        with self.directory_fd() as fd:
            return set(os.listdir(fd))

    def checkpoint(self, manifest):
        # Called under the execution lock. Replacement keeps the previous
        # checkpoint readable until the new one has been flushed.
        with self.directory_fd() as fd:
            _reject_alias(fd, "progress.json", allow_exact=True)
            temporary = ".progress-" + uuid4().hex + ".tmp"
            handle = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             0o600, dir_fd=fd)
            try:
                with os.fdopen(handle, "wb") as stream:
                    stream.write(encode(manifest))
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, "progress.json", src_dir_fd=fd, dst_dir_fd=fd)
                os.fsync(fd)
            finally:
                try:
                    os.unlink(temporary, dir_fd=fd)
                except FileNotFoundError:
                    pass

    def begin(self, assignment, context):
        self.write("progress.json", encode({"records": [], "measurement": None}))
        self.write("context.json", encode({"assignment": assignment, "context": context}))

    def seal(self, encoded):
        # The intent retains the same permitted artifact, including on a crash before publication.
        self.write("payload.json", encoded)
        self.write("intent.json", encode({"batch_sha256": sha(encoded)}))

    def intended(self, maximum):
        intent = decode(self.read("intent.json", 256), 256)
        require(isinstance(intent, dict) and set(intent) == {"batch_sha256"}, "E_INTENT")
        validate_type(intent["batch_sha256"], "digest")
        try:
            payload = self.read("payload.json", maximum)
        except FileNotFoundError:
            payload = read_workspace(self.root, self.output, maximum)
        require(sha(payload) == intent["batch_sha256"], "E_INTENT")
        return payload

    def _confirm_destination(self, encoded):
        with open_workspace_file(self.root, self.output, sync=True) as stream:
            if stream.read(len(encoded) + 1) != encoded:
                raise FileExistsError("Extraction destination collision")

    def publish(self, encoded):
        try:
            self._confirm_destination(encoded)
        except FileNotFoundError:
            try:
                publish_bytes(self.root, self.output, encoded)
            except FileExistsError:
                self._confirm_destination(encoded)
