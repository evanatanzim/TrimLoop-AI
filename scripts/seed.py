import asyncio
from sqlalchemy import select, func
from app.db.session import session_factory, get_engine
from app.modules.materials.models import Material
from app.modules.materials.schemas import MaterialCreate

# Fictional inventory for a single demonstration factory.
ROWS = [
    ('BTN-001','Black button','button','18L','black',12000,'pcs','2.50','', 'factory','allowed','approved'),
    ('BTN-002','Black button (second lot)','button','18L','black',3000,'pcs','2.30','', 'factory','allowed','pending'),
    ('BTN-003','Black button (buyer lot)','button','18L','black',2000,'pcs','2.50','Buyer A','buyer','restricted','approved'),
    ('BTN-004','White button','button','20L','white',8000,'pcs','3.00','', 'factory','allowed','approved'),
    ('BTN-005','Black button','button','20L','black',6000,'pcs','3.00','', 'factory','allowed','approved'),
    ('ZIP-001','Navy zipper','zipper','7-inch','navy',5000,'pcs','12.00','', 'factory','allowed','approved'),
    ('ZIP-002','Black zipper','zipper','9-inch','black',2800,'pcs','15.00','', 'factory','allowed','pending'),
    ('ZIP-003','Black zipper','zipper','7-inch','black',2000,'pcs','12.00','', 'factory','allowed','approved'),
    ('THR-001','White polyester thread','thread','40/2 polyester','white',350,'cone','110.00','', 'factory','allowed','approved'),
    ('THR-002','Black polyester thread','thread','40/2 polyester','black',240,'cone','110.00','', 'factory','allowed','approved'),
    ('THR-003','Navy polyester thread','thread','40/2 polyester','navy',90,'cone','112.00','', 'unknown','unknown','approved'),
    ('LBL-001','Buyer A woven label','label','50x20 mm','black',8000,'pcs','2.00','Buyer A','buyer','restricted','approved'),
    ('LBL-002','Generic size label','label','size M','white',1500,'pcs','1.00','', 'factory','allowed','approved'),
    ('TAG-001','Buyer B hangtag','hangtag','60x40 mm','white',4500,'pcs','3.50','Buyer B','buyer','restricted','approved'),
    ('ELS-001','Black elastic','elastic','25 mm','black',2000,'metre','8.00','', 'factory','allowed','pending'),
    ('ELS-002','Black elastic','elastic','25 mm','black',1000,'metre','8.00','', 'factory','allowed','approved'),
    ('ELS-003','White elastic','elastic','20 mm','white',750,'metre','7.00','', 'factory','allowed','approved'),
    ('PKG-001','Transparent polybag','packaging','30x40 cm','clear',15000,'pcs','1.80','', 'factory','allowed','approved'),
    ('PKG-002','Transparent polybag','packaging','25x35 cm','clear',6000,'pcs','1.50','', 'factory','unknown','approved'),
    ('PKG-003','Damaged polybag lot','packaging','30x40 cm','clear',1000,'pcs','1.80','', 'factory','allowed','rejected'),
]
FIELDS = ['material_code','name','category','specification','colour','quantity','unit','unit_cost','buyer','ownership','restriction','quality_status']


async def seed():
    async with session_factory()() as session:
        # Only seed an empty materials table, so a restart does not undo deletions or edits.
        if await session.scalar(select(func.count()).select_from(Material)):
            print('Materials already exist; seed skipped.')
            return
        for index, row in enumerate(ROWS):
            data = dict(zip(FIELDS, row), warehouse_location=f'Rack {index // 4 + 1}-{index % 4 + 1}', source_order=f'DEMO-{101 + index}')
            session.add(Material(**MaterialCreate.model_validate(data).model_dump()))
        await session.commit()
    print('Seeded 20 fictional material lots.')


async def main():
    try:
        await seed()
    finally:
        await get_engine().dispose()


if __name__ == '__main__':
    asyncio.run(main())
