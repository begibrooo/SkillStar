import sys
from unittest.mock import MagicMock

# Helper to create pass-through decorators for routers
class PassThroughRouter:
    def __init__(self, *args, **kwargs):
        pass
    def __getattr__(self, name):
        def decorator_factory(*args, **kwargs):
            def decorator(func):
                return func
            return decorator
        return decorator_factory

# Mock sqlalchemy and its submodules if not present
if 'sqlalchemy' not in sys.modules:
    sqla = MagicMock()
    
    class MockBase:
        metadata = MagicMock()
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
        
    sqla.orm.DeclarativeBase = MockBase
    
    # Custom non-mock function to prevent InvalidSpecError when called with mock objects
    def mock_mapped_column(*args, **kwargs):
        return MagicMock()
    
    sqla.orm.mapped_column = mock_mapped_column
    sqla.orm.Mapped = MagicMock
    from unittest.mock import AsyncMock
    class MockAsyncSession(MagicMock):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.add = MagicMock()
            self.commit = AsyncMock()
            self.rollback = AsyncMock()
            self.flush = AsyncMock()
            self.refresh = AsyncMock()

    sqla.ext.asyncio.AsyncSession = MockAsyncSession
    sqla.ext.asyncio.create_async_engine = MagicMock
    sqla.ext.asyncio.async_sessionmaker = MagicMock
    
    class MockHybridProperty:
        def __init__(self, fget, fset=None, fdel=None, expr=None):
            self.fget = fget
            self.fset = fset
            self.expr = expr
        def __get__(self, instance, owner):
            if instance is None:
                return self
            return self.fget(instance)
        def __set__(self, instance, value):
            if self.fset:
                self.fset(instance, value)
        def setter(self, fset):
            self.fset = fset
            return self
        def expression(self, expr):
            self.expr = expr
            return self
            
    sqla.ext.hybrid = MagicMock()
    sqla.ext.hybrid.hybrid_property = MockHybridProperty
    
    sqla.BigInteger = MagicMock()
    sqla.String = MagicMock()
    sqla.DateTime = MagicMock()
    sqla.Enum = MagicMock()
    sqla.text = MagicMock()
    
    sys.modules['sqlalchemy'] = sqla
    sys.modules['sqlalchemy.orm'] = sqla.orm
    sys.modules['sqlalchemy.ext.asyncio'] = sqla.ext.asyncio
    sys.modules['sqlalchemy.ext.hybrid'] = sqla.ext.hybrid

# Mock aiogram and its submodules if not present
if 'aiogram' not in sys.modules:
    class MockBaseMiddleware:
        pass

    aiog = MagicMock()
    aiog.Router = PassThroughRouter
    aiog.Bot = MagicMock
    aiog.Dispatcher = MagicMock
    aiog.BaseMiddleware = MockBaseMiddleware
    
    sys.modules['aiogram'] = aiog
    sys.modules['aiogram.types'] = MagicMock()
    sys.modules['aiogram.filters'] = MagicMock()
    
    class MockTelegramAPIError(Exception):
        pass
    class MockTelegramBadRequest(MockTelegramAPIError):
        pass
    
    aiog_exceptions = MagicMock()
    aiog_exceptions.TelegramAPIError = MockTelegramAPIError
    aiog_exceptions.TelegramBadRequest = MockTelegramBadRequest
    sys.modules['aiogram.exceptions'] = aiog_exceptions
    
    fsm_state = MagicMock()
    fsm_state.StatesGroup = MagicMock
    fsm_state.State = MagicMock
    sys.modules['aiogram.fsm.state'] = fsm_state
    
    fsm_context = MagicMock()
    fsm_context.FSMContext = MagicMock
    sys.modules['aiogram.fsm.context'] = fsm_context

# Mock fastapi if not present
if 'fastapi' not in sys.modules:
    fa = MagicMock()
    fa.FastAPI = MagicMock
    fa.APIRouter = PassThroughRouter
    fa.Depends = MagicMock
    sys.modules['fastapi'] = fa

# Mock pydantic if not present
if 'pydantic' not in sys.modules:
    pyd = MagicMock()
    class MockBaseModel:
        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
    pyd.BaseModel = MockBaseModel
    sys.modules['pydantic'] = pyd
