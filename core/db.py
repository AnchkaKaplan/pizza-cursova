# project_name/db.py
from django.conf import settings
import psycopg
from psycopg.rows import dict_row


def get_connection():
  db = settings.DATABASES['default']
  return psycopg.connect(
      host=db.get('HOST', 'localhost'),
      dbname=db['NAME'],
      user=db['USER'],
      password=db['PASSWORD'],
      port=db.get('PORT', '5432'),
      row_factory=dict_row,
  )
