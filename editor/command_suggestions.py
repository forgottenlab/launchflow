"""Curated Professional Command-step suggestions.

The catalog is editor-only. It does not change command execution, export
runners, or the stored plan schema. Suggestions are prefix matches; the
caller decides when to insert a chosen item.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
import os
from pathlib import Path


KIND_COMMAND = "command"
KIND_FLAG = "flag"

_PATH_SUFFIXES = (".exe", ".bat", ".cmd", ".com")
_MAX_PATH_NAMES = 2000

# Frequent Windows and developer commands. Flags are the common dash or
# slash forms a user is likely to type after the command name.
COMMAND_FLAGS: dict[str, tuple[str, ...]] = {
    "black": ("--check", "--diff", "--help"),
    "cargo": ("--version", "--help", "--release", "-q"),
    "choco": ("--help", "--version", "-y"),
    "cmake": ("--build", "--install", "-S", "-B", "-D"),
    "cmd": ("/c", "/k", "/q"),
    "code": ("--help", "--version", "-g", "-n", "-w"),
    "conda": ("--help", "--version", "-y", "-n", "-p"),
    "copy": ("/Y", "/V"),
    "curl": ("-I", "-L", "-O", "-o", "-X", "-H", "-d", "--help"),
    "del": ("/P", "/F", "/Q", "/S"),
    "dir": ("/w", "/b", "/s", "/a", "/o"),
    "docker": ("--help", "--version", "--rm", "-t", "-d", "-p", "-v"),
    "dotnet": ("--version", "--help", "-c"),
    "explorer": (),
    "git": ("--version", "--help", "-C", "-c", "--no-pager"),
    "go": ("-C", "--help"),
    "ipconfig": ("/all", "/renew", "/release"),
    "java": ("-version", "-jar", "-cp", "--help"),
    "javac": ("-d", "-cp", "--help"),
    "mkdir": (),
    "move": ("/Y",),
    "mvn": ("-q", "-D", "-P", "--help"),
    "mypy": ("--strict", "--help"),
    "node": ("--version", "--help", "-e", "-p", "--check"),
    "notepad": (),
    "npm": ("--version", "--help", "-g", "--silent", "--save-dev"),
    "npx": ("--yes", "--help", "--package"),
    "ping": ("-n", "-t", "-l", "-4", "-6"),
    "pip": ("--upgrade", "--user", "--help", "-q", "-v", "--version"),
    "pip3": ("--upgrade", "--user", "--help", "-q", "-v", "--version"),
    "pnpm": ("--version", "--help", "-g", "--filter"),
    "powershell": (
        "-NoProfile",
        "-ExecutionPolicy",
        "-File",
        "-Command",
        "-NoLogo",
        "-Help",
    ),
    "pwsh": (
        "-NoProfile",
        "-ExecutionPolicy",
        "-File",
        "-Command",
        "-NoLogo",
        "-Help",
    ),
    "py": ("-3", "-2", "-0", "-h", "-m", "-c", "--version", "--help"),
    "pytest": ("-q", "-k", "-x", "-v", "--pdb", "--help"),
    "python": ("-m", "-c", "-u", "-V", "-h", "--version", "--help", "-W", "-B"),
    "python3": ("-m", "-c", "-u", "-V", "-h", "--version", "--help", "-W", "-B"),
    "pythonw": ("-m", "-c", "-u", "-V", "-h", "--version", "--help"),
    "ruff": ("--fix", "--help", "--version"),
    "scoop": ("--help",),
    "scp": ("-r", "-P", "-i"),
    "ssh": ("-L", "-R", "-p", "-i", "-A"),
    "tar": ("-x", "-c", "-v", "-f", "-z", "-C"),
    "taskkill": ("/PID", "/IM", "/F", "/T"),
    "tasklist": ("/FI", "/V", "/SVC"),
    "wget": ("-O", "-q", "-c", "--help"),
    "where": ("/R",),
    "whoami": ("/all",),
    "winget": ("--help", "--version", "--silent", "--id"),
    "yarn": ("--version", "--help", "-s"),
}

# Shell builtins and other frequent names that may not appear as PATH files.
EXTRA_COMMAND_NAMES: tuple[str, ...] = (
    "call",
    "cd",
    "cls",
    "echo",
    "rd",
    "rmdir",
    "set",
    "start",
    "type",
)

_path_name_cache: tuple[str, ...] | None = None


@dataclass(frozen=True)
class CommandSuggestion:
    """One replacement the user can choose for the current token."""

    kind: str
    text: str
    start: int
    end: int
    label: str = ""


def curated_command_names() -> tuple[str, ...]:
    """Return the built-in command names, including shell extras."""

    names = set(COMMAND_FLAGS) | set(EXTRA_COMMAND_NAMES)
    return tuple(sorted(names))


def reset_path_command_name_cache_for_tests() -> None:
    """Clear the cached PATH basename list."""

    global _path_name_cache
    _path_name_cache = None


def list_path_command_names(
    path_value: str | None = None,
    *,
    pathsep: str | None = None,
    listdir: Callable[[str], Iterable[str]] | None = None,
    is_file: Callable[[str], bool] | None = None,
    use_cache: bool = True,
) -> tuple[str, ...]:
    """Return executable basenames from PATH directories only.

    Each directory is listed once and is not walked recursively. Missing
    directories and permission errors are skipped. Results are cached for
    the process unless ``use_cache`` is false or test doubles are provided.
    """

    global _path_name_cache
    injected = path_value is not None or listdir is not None or is_file is not None
    if use_cache and not injected and _path_name_cache is not None:
        return _path_name_cache

    raw = os.environ.get("PATH", "") if path_value is None else path_value
    separator = os.pathsep if pathsep is None else pathsep
    list_entries = listdir or os.listdir
    check_file = is_file or (lambda candidate: Path(candidate).is_file())
    collected: list[str] = []
    seen: set[str] = set()
    for directory in raw.split(separator):
        directory = directory.strip().strip('"')
        if not directory:
            continue
        try:
            entries = list_entries(directory)
        except OSError:
            continue
        for entry in entries:
            name = _command_name_from_entry(entry)
            if not name:
                continue
            key = name.lower()
            if key in seen:
                continue
            try:
                if not check_file(str(Path(directory) / entry)):
                    continue
            except OSError:
                continue
            seen.add(key)
            collected.append(name)
            if len(collected) >= _MAX_PATH_NAMES:
                result = tuple(collected)
                if use_cache and not injected:
                    _path_name_cache = result
                return result

    result = tuple(collected)
    if use_cache and not injected:
        _path_name_cache = result
    return result


def current_token(text: str, cursor: int) -> tuple[int, int, str]:
    """Return the ``[start, end)`` span and text of the token at ``cursor``."""

    if cursor < 0 or cursor > len(text):
        raise ValueError("cursor is outside the command text")
    line_start, line_end = _line_bounds(text, cursor)
    start = cursor
    while start > line_start and not text[start - 1].isspace():
        start -= 1
    end = cursor
    while end < line_end and not text[end].isspace():
        end += 1
    return start, end, text[start:end]


def first_command_token(text: str, cursor: int) -> str:
    """Return the first token on the current line, or an empty string."""

    line_start, line_end = _line_bounds(text, cursor)
    index = line_start
    while index < line_end and text[index].isspace():
        index += 1
    end = index
    while end < line_end and not text[end].isspace():
        end += 1
    return text[index:end]


def canonical_command_name(token: str) -> str:
    """Strip quotes, path components, and Windows executable suffixes."""

    cleaned = token.strip().strip('"').strip("'")
    if not cleaned:
        return ""
    name = Path(cleaned).name
    lowered = name.lower()
    for suffix in _PATH_SUFFIXES:
        if lowered.endswith(suffix):
            return name[: -len(suffix)]
    return name


def suggestions_for(
    text: str,
    cursor: int,
    *,
    extra_commands: Sequence[str] = (),
) -> tuple[CommandSuggestion, ...]:
    """Return prefix suggestions for the token at ``cursor``.

    An empty prefix does not produce a command list. Flag suggestions appear
    only when the current token starts with ``-`` or ``/`` and a command is
    already present on the line. Nothing is inserted automatically.
    """

    start, end, token = current_token(text, cursor)
    line_start, _line_end = _line_bounds(text, cursor)
    leading = line_start
    while leading < start and text[leading].isspace():
        leading += 1
    is_first_token = leading == start

    if _is_flag_prefix(token):
        if is_first_token:
            return ()
        command = canonical_command_name(first_command_token(text, cursor))
        return tuple(
            CommandSuggestion(KIND_FLAG, flag, start, end, flag)
            for flag in suggest_flags(command, token)
        )

    if not is_first_token or not token:
        return ()
    return tuple(
        CommandSuggestion(KIND_COMMAND, name, start, end, name)
        for name in suggest_commands(token, extra_commands=extra_commands)
    )


def suggest_commands(
    prefix: str,
    *,
    extra_commands: Sequence[str] = (),
) -> tuple[str, ...]:
    """Return curated, then extra, command names that start with ``prefix``."""

    needle = prefix.lower()
    if not needle:
        return ()
    curated = _prefixed(curated_command_names(), needle)
    extras: list[str] = []
    seen = {name.lower() for name in curated}
    for name in extra_commands:
        cleaned = canonical_command_name(str(name))
        key = cleaned.lower()
        if not cleaned or key in seen or not key.startswith(needle):
            continue
        seen.add(key)
        extras.append(cleaned)
    extras = _sort_names(extras, needle)
    return curated + extras


def suggest_flags(command: str, prefix: str) -> tuple[str, ...]:
    """Return flags for ``command`` that start with ``prefix``."""

    if not _is_flag_prefix(prefix):
        return ()
    flags = COMMAND_FLAGS.get(canonical_command_name(command).lower(), ())
    if prefix.startswith("--"):
        candidates = [flag for flag in flags if flag.startswith("--")]
    elif prefix.startswith("-"):
        candidates = [flag for flag in flags if flag.startswith("-")]
    else:
        candidates = [flag for flag in flags if flag.startswith("/")]
    needle = prefix.lower()
    return tuple(flag for flag in candidates if flag.lower().startswith(needle))


def apply_suggestion(text: str, suggestion: CommandSuggestion) -> str:
    """Replace the suggested span and add a trailing space when useful."""

    if suggestion.start < 0 or suggestion.end > len(text) or suggestion.start > suggestion.end:
        raise ValueError("suggestion span is outside the command text")
    replacement = suggestion.text
    trailing = text[suggestion.end :]
    if replacement and not replacement.endswith(" ") and not trailing.startswith((" ", "\n")):
        replacement += " "
    return text[: suggestion.start] + replacement + trailing


def _line_bounds(text: str, cursor: int) -> tuple[int, int]:
    start = text.rfind("\n", 0, cursor) + 1
    end = text.find("\n", cursor)
    if end < 0:
        end = len(text)
    return start, end


def _is_flag_prefix(token: str) -> bool:
    return token.startswith("-") or token.startswith("/")


def _command_name_from_entry(entry: str) -> str:
    name = Path(entry).name
    if name in {".", ".."}:
        return ""
    lowered = name.lower()
    for suffix in _PATH_SUFFIXES:
        if lowered.endswith(suffix):
            return name[: -len(suffix)]
    return ""


def _prefixed(names: Iterable[str], needle: str) -> tuple[str, ...]:
    return _sort_names((name for name in names if name.lower().startswith(needle)), needle)


def _sort_names(names: Iterable[str], needle: str) -> tuple[str, ...]:
    unique: list[str] = []
    seen: set[str] = set()
    for name in names:
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(name)
    unique.sort(key=lambda name: (name.lower() != needle, len(name), name.lower()))
    return tuple(unique)
