from typing import Annotated

import asyncpg
from fastapi import Depends

from db.connection import get_pool

PoolDep = Annotated[asyncpg.Pool, Depends(get_pool)]
