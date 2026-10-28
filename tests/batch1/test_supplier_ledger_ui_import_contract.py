"""Supplier ledger component import contract; no app edits or browser retries."""
import re
from pathlib import Path

def test_ledger_uses_heart_badge_not_always_open_attachment_viewer():
    ledger=Path('/app/frontend/src/components/ledger/LedgerEntries.jsx').read_text()
    attachments=Path('/app/frontend/src/components/AttachmentHeartBadge.js').read_text()
    default=re.search(r'export default (\w+)',attachments).group(1)
    default_import=re.search(r'import (\w+) from [\'"]\.\./AttachmentHeartBadge[\'"]',ledger)
    assert not default_import or default == 'AttachmentHeartBadge', (
        f'Ledger imports {default_import.group(1)} as default, but default exports {default}; '
        'one unconditional fullscreen viewer per invoice/payment replaces the badge.'
    )