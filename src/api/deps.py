from typing import Annotated

import asyncpg
from fastapi import Depends

from src.db.connection import get_pool

PoolDep = Annotated[asyncpg.Pool, Depends(get_pool)]
