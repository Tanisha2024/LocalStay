from sqlalchemy import inspect
from .database import Base,engine
from . import models

def initialize_database():
    Base.metadata.create_all(bind=engine)
    inspector=inspect(engine)
    table_names=inspector.get_table_names()
    print("\n================LOCALSTAY DATABASE================")
    print("\nTables created:")
    for table_name in table_names:
        print("-",table_name)
    print("\nTotal tables:",len(table_names))
    print("\nDatabase location:")
    print(engine.url.database)
    print("\nDatabase initialisation completed")
if __name__ =='__main__':
    initialize_database()