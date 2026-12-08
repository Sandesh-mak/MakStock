import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('MAKSTOCK_DB_PATH', os.path.join(BASE_DIR, 'makstock.db'))
JWT_SECRET = os.environ.get('MAKSTOCK_JWT_SECRET', 'makstock-local-dev-secret-key-2026-32bytes!')
JWT_ALGORITHM = 'HS256'
JWT_EXPIRY_MINUTES = 480
