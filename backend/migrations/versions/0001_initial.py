"""Initial schema, frozen independently of runtime models."""
from alembic import op
import sqlalchemy as sa
revision='0001'; down_revision=None; branch_labels=None; depends_on=None

def upgrade():
    op.create_table('users',sa.Column('id',sa.Integer,primary_key=True),sa.Column('email',sa.String(254),nullable=False,unique=True),sa.Column('password',sa.Text,nullable=False),sa.Column('role',sa.String(20),nullable=False))
    op.create_table('incidents',sa.Column('id',sa.Integer,primary_key=True),sa.Column('owner',sa.Integer,sa.ForeignKey('users.id'),nullable=False),sa.Column('title',sa.String(200),nullable=False),sa.Column('service',sa.String(80),nullable=False),sa.Column('severity',sa.String(10),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('created',sa.String(40),nullable=False),sa.Column('resolved',sa.String(40)),sa.Column('telemetry',sa.JSON,nullable=False),sa.Column('investigation',sa.JSON))
    op.create_table('documents',sa.Column('id',sa.Integer,primary_key=True),sa.Column('owner',sa.Integer,sa.ForeignKey('users.id'),nullable=False),sa.Column('name',sa.String(200),nullable=False),sa.Column('version',sa.Integer,nullable=False),sa.Column('service',sa.String(80),nullable=False),sa.Column('visibility',sa.String(20),nullable=False),sa.UniqueConstraint('owner','name','version'))
    op.create_table('chunks',sa.Column('id',sa.Integer,primary_key=True),sa.Column('document_id',sa.Integer,sa.ForeignKey('documents.id'),nullable=False),sa.Column('position',sa.Integer,nullable=False),sa.Column('text',sa.Text,nullable=False),sa.Column('embedding',sa.JSON,nullable=False))
    op.create_table('actions',sa.Column('id',sa.Integer,primary_key=True),sa.Column('incident_id',sa.Integer,sa.ForeignKey('incidents.id'),nullable=False),sa.Column('owner',sa.Integer,sa.ForeignKey('users.id'),nullable=False),sa.Column('kind',sa.String(40),nullable=False),sa.Column('status',sa.String(20),nullable=False),sa.Column('result',sa.Text,nullable=False))
    op.create_table('audit',sa.Column('id',sa.Integer,primary_key=True),sa.Column('actor',sa.Integer,sa.ForeignKey('users.id'),nullable=False),sa.Column('event',sa.String(80),nullable=False),sa.Column('detail',sa.Text,nullable=False),sa.Column('created',sa.String(40),nullable=False))
    op.create_table('evaluations',sa.Column('id',sa.Integer,primary_key=True),sa.Column('owner',sa.Integer,sa.ForeignKey('users.id'),nullable=False),sa.Column('result',sa.JSON,nullable=False))
    for table,col in [('incidents','owner'),('documents','owner'),('chunks','document_id'),('actions','incident_id'),('audit','actor'),('evaluations','owner')]: op.create_index(f'ix_{table}_{col}',table,[col])

def downgrade():
    for table in ['evaluations','audit','actions','chunks','documents','incidents','users']: op.drop_table(table)
