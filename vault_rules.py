"""Item 639 (19 Dec 2026): which HOT Leads files are kept behind the firm's sign-in, and which stay on the public site.

Kept behind the sign-in (the vault): every page and data file that carries a prospect, a note, an outreach record or an internal
record. Public: the program (engine, scripts, styles), the hashed suppression list (hashes only, by design), the marketing pages a
prospect is sent to (touch, poster, who we are), images, and the method and build documents that hold no prospect.
"""
import os, re

PUBLIC_HTML = re.compile(r'^(touch-\d.*|poster\d?-.*|poster-.*|who-we-are-what-we-do|dashrite-proposition|mentorbox-dashrite)\.html$')
PUBLIC_DATA = {'suppression-hashed.json', 'practice-openers.json'}
PUBLIC_BINARY = {'DashRite-Business-Health-Assessment.pdf', 'DashRite-Business-Health-Assessment.docx'}
DATA_EXT = ('.json', '.jsonl', '.csv', '.tsv', '.txt')
BINARY_EXT = ('.docx', '.pdf', '.xlsx', '.pptx')
NEVER = ('.git',)


def kind(path):
    """'vault' (kept behind the sign-in), 'vault-binary', 'public' or 'skip'."""
    name = os.path.basename(path)
    if path.split('/')[0] in NEVER or '/' in path: return 'skip'
    if name.endswith('.html'): return 'public' if PUBLIC_HTML.match(name) else 'vault'
    if name.endswith(DATA_EXT): return 'public' if name in PUBLIC_DATA or name == 'robots.txt' else 'vault'
    if name.endswith(BINARY_EXT): return 'public' if name in PUBLIC_BINARY else 'vault-binary'
    return 'public'


def files(root='.'):
    return sorted(f for f in os.listdir(root) if os.path.isfile(os.path.join(root, f)) and not f.startswith('.'))
