from pathlib import Path

root = Path('backend')
for path in root.rglob('*.py'):
    text = path.read_text(encoding='utf-8')
    new = text
    new = new.replace('from app.', 'from backend.app.')
    new = new.replace('import app.', 'import backend.app.')
    new = new.replace('from app import ', 'from backend.app import ')
    if new != text:
        path.write_text(new, encoding='utf-8')
        print('updated', path)

init = root / '__init__.py'
if not init.exists():
    init.write_text('# backend package\n', encoding='utf-8')
    print('created', init)
