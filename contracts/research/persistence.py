"""Publish complete catalogs under an operator-authorized local workspace."""

import errno
import json
import os
import stat
from contextlib import ExitStack
from uuid import uuid4

from .execution import validate_for_publication


class PublicationUnverifiedError(OSError):
    """The destination may exist after a failed publication verification."""


def _open_directory(stack, name, parent=None):
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    stack.callback(os.close, fd)
    return fd


def _open_root(stack, root):
    root = os.fspath(root)
    if root == "/" or not root.startswith("/") or any(
        part in ("", ".", "..") for part in root[1:].split("/")
    ):
        raise ValueError("Provide the approved absolute workspace path without symlinks or dot components")
    fd = _open_directory(stack, "/")
    for part in root[1:].split("/"):
        fd = _open_directory(stack, part, fd)
    return fd


def _trusted_directory(fd, device):
    info = os.fstat(fd)
    if info.st_uid != os.geteuid() or info.st_mode & 0o022 or info.st_dev != device:
        raise PermissionError("Artifact directories must be owned by the execution user, "
                              "on the workspace filesystem and protected from group/other writes")
    return info


def _reject_alias(parent, name, *, allow_exact=False):
    for entry in os.listdir(parent):
        if entry.casefold() == name.casefold() and (entry != name or not allow_exact):
            raise FileExistsError(errno.EEXIST, "Artifact path already exists or aliases an existing path", name)


def _verify_chain(workspace_root, parents, expected):
    with ExitStack() as stack:
        fd = _open_root(stack, workspace_root)
        identity = os.fstat(expected[0])
        for depth, original in enumerate(expected):
            if depth:
                fd = _open_directory(stack, parents[depth - 1], fd)
            if not os.path.samestat(_trusted_directory(fd, identity.st_dev), os.fstat(original)):
                raise OSError("Workspace or artifact directory changed during publication")


def _verify_artifact(parent, filename, staged, encoded, original_assignment):
    _verify_bytes(parent, filename, staged, encoded)
    validate_for_publication(json.loads(encoded), original_assignment)


def _verify_bytes(parent, filename, staged, encoded):
    fd = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(fd, "rb") as saved:
        info = os.fstat(saved.fileno())
        if not stat.S_ISREG(info.st_mode) or not os.path.samestat(info, staged):
            raise OSError("Read-back did not open the published file")
        data = saved.read(len(encoded) + 1)
    if data != encoded:
        raise OSError("Read-back bytes differ from the validated payload")


def persist_catalog(workspace_root, catalog, original_assignment):
    validate_for_publication(catalog, original_assignment)
    encoded = (json.dumps(catalog, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode("utf-8")
    path = catalog["artifact_path"]
    return publish_bytes(workspace_root, path, encoded, lambda parent, name, info:
                         _verify_artifact(parent, name, info, encoded, original_assignment))


def publish_bytes(workspace_root, path, encoded, verify=None):
    """Atomically publish validated bytes at a caller-derived workspace path."""
    import fcntl

    parts = path.split("/")
    if any(part in ("", ".", "..") or "\\" in part for part in parts):
        raise ValueError("Invalid relative publication path")
    *parents, filename = parts
    if (
        not {"O_DIRECTORY", "O_NOFOLLOW", "O_NONBLOCK"} <= set(dir(os))
        or not {os.open, os.mkdir, os.link, os.unlink} <= os.supports_dir_fd
        or os.listdir not in os.supports_fd
        or os.link not in os.supports_follow_symlinks
    ):
        raise RuntimeError("Safe publication requires descriptor-relative, no-follow filesystem support")

    with ExitStack() as stack:
        fd = _open_root(stack, workspace_root)
        device = os.fstat(fd).st_dev
        _trusted_directory(fd, device)
        fcntl.flock(fd, fcntl.LOCK_EX)
        chain = [fd]
        _verify_chain(workspace_root, [], chain)
        for part in parents:
            _reject_alias(fd, part, allow_exact=True)
            try:
                os.mkdir(part, mode=0o700, dir_fd=fd)
            except FileExistsError:
                pass
            fd = _open_directory(stack, part, fd)
            _trusted_directory(fd, device)
            chain.append(fd)

        _reject_alias(fd, filename)
        # Detect unsupported directory sync before staging or publishing a catalog.
        for directory in reversed(chain):
            os.fsync(directory)

        _verify_chain(workspace_root, parents, chain)
        temporary = ".catalog-" + uuid4().hex + ".tmp"
        staged_fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                            0o600, dir_fd=fd)
        published = False
        try:
            try:
                with os.fdopen(staged_fd, "wb") as staged:
                    staged.write(encoded)
                    staged.flush()
                    os.fsync(staged.fileno())
                    info = os.fstat(staged.fileno())
                    _verify_chain(workspace_root, parents, chain)
                    os.link(temporary, filename, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
                    published = True
                    if verify is None:
                        _verify_bytes(fd, filename, info, encoded)
                    else:
                        verify(fd, filename, info)
            finally:
                os.unlink(temporary, dir_fd=fd)
                os.fsync(fd)
            _verify_chain(workspace_root, parents, chain)
        except OSError as error:
            if published:
                raise PublicationUnverifiedError(
                    "Publication could not be verified; destination may exist. Inspect it before retrying"
                ) from error
            raise
        return path
