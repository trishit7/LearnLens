import fnmatch

patterns = [
    'processed/contact_messages.json',
    '*contact_messages*.json',
    'contact_messages.json',
    '*.env',
    '.env',
    '.env.*',
    '*.pem',
    '*.key',
    'secrets/',
    'credentials.json',
    '__pycache__/',
    '*.py[cod]',
    '.pytest_cache/'
]

sensitive_files = [
    'processed/contact_messages.json',
    '.env',
    '.env.production',
    'contact_messages.json',
    '__pycache__/main.cpython-313.pyc'
]

for sf in sensitive_files:
    matched = any(fnmatch.fnmatch(sf, p) or fnmatch.fnmatch(sf.split('/')[-1], p) for p in patterns)
    print(f'Sensitive file "{sf}" ignored by patterns: {matched}')
    assert matched, f'FAILED TO IGNORE {sf}'

print('\nAll sensitive files are strictly matched and ignored!')
