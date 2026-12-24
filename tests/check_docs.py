"""Check the repository's paired Markdown guides without fetching external pages."""
from collections import Counter
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
ENGLISH_DEFAULTS = {'CLAUDE.md', 'backdrop/LICENSES.md'}
LINK = re.compile(r'!?\[[^\]\n]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')


def counterpart(name):
    if name.endswith(('.ko.md', '.en.md')):
        return name[:-6] + '.md'
    return name[:-3] + ('.ko.md' if name in ENGLISH_DEFAULTS else '.en.md')


def prose(text):
    """Exclude fenced code examples from the repository's inline-link checks."""
    fence = ''
    for number, line in enumerate(text.splitlines(), 1):
        if fence:
            if line.strip().startswith(fence):
                fence = ''
        elif line.lstrip().startswith(('```', '~~~')):
            fence = line.lstrip()[:3]
        else:
            yield number, line


def anchors(text):
    used = set()
    for _, line in prose(text):
        match = re.match(r'^#{1,6}\s+(.+)', line)
        if not match:
            continue
        title = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', match[1].strip()).lower()
        slug = ''.join(c for c in title if c in ' _-' or unicodedata.category(c)[0] in 'LMN')
        base = slug.replace(' ', '-')
        value = base
        index = 0
        while value in used:
            index += 1
            value = f'{base}-{index}'
        used.add(value)
    return used


def check(files, pages):
    targets = files | {str(p) for name in files for p in PurePosixPath(name).parents}
    headings = {name: anchors(text) for name, text in pages.items()}
    errors = []
    counts = Counter()
    for name, text in sorted(pages.items()):
        other = counterpart(name)
        paired = False
        for number, line in prose(text):
            for link in LINK.findall(line):
                parts = urlsplit(link)
                if parts.scheme or parts.netloc:
                    continue
                path = unquote(parts.path)
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
                counts['links'] += 1
                if target not in targets:
                    errors.append(f'{name}:{number}: missing target {link}')
                elif parts.fragment and target in headings:
                    counts['sections'] += 1
                    if unquote(parts.fragment) not in headings[target]:
                        errors.append(f'{name}:{number}: missing heading {link}')
                if target == other:
                    paired = True
        if other not in pages:
            errors.append(f'{name}: missing translation {other}')
        elif not paired:
            errors.append(f'{name}: missing language link to {other}')
    return errors, counts


def main():
    listing = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT)
    files = {name for name in listing.decode('utf8').split('\0') if name and (ROOT / name).is_file()}
    if any(name.casefold().startswith('plans/') for name in files):
        sys.exit('Keep internal development plans out of the published repository.')
    pages = {name: (ROOT / name).read_text('utf-8-sig') for name in files if name.endswith('.md')}
    if not pages:
        sys.exit('No Markdown files found')
    errors, counts = check(files, pages)
    if errors:
        sys.exit('\n'.join(errors))
    print(f"{len(pages)//2} language pairs, {counts['links']} local links, {counts['sections']} section links OK")


if __name__ == '__main__':
    main()
