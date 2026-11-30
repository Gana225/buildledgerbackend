"""PostgreSQL consistent backup/restore via pg_dump/pg_restore. Run from project root.
Usage: python backup_database.py backup /secure/backups/buildledger.dump
       python backup_database.py restore /secure/backups/buildledger.dump --confirm
Restore into an EMPTY database after creating schema/database, with app offline.
"""
import argparse
import os
import subprocess
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent / '.env')
parser=argparse.ArgumentParser()
parser.add_argument('action',choices=['backup','restore'])
parser.add_argument('file')
parser.add_argument('--confirm',action='store_true')
args=parser.parse_args()
if args.action=='restore' and not args.confirm: parser.error('Restore requires --confirm and a dedicated empty destination database')
required=['DB_NAME','DB_USER','DB_PASSWORD','DB_HOST','DB_PORT']
if any(not os.getenv(key) for key in required):parser.error('Missing PostgreSQL DB_* environment settings')
env=os.environ.copy();env['PGPASSWORD']=os.environ['DB_PASSWORD']
base=['-h',os.environ['DB_HOST'],'-p',os.environ['DB_PORT'],'-U',os.environ['DB_USER'],'-d',os.environ['DB_NAME']]
if args.action=='backup':
    Path(args.file).parent.mkdir(parents=True,exist_ok=True)
    cmd=['pg_dump',*base,'--format=custom','--no-owner','--no-acl','--file',args.file]
else:
    cmd=['pg_restore',*base,'--no-owner','--no-acl','--exit-on-error','--single-transaction',args.file]
subprocess.run(cmd,env=env,check=True)
print(f'{args.action} completed successfully: {args.file}')
