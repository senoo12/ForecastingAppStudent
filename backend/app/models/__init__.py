"""Import semua model supaya terdaftar di Base.metadata (dipakai create_all & Alembic)."""
from app.models.forecast import ForecastResult, ForecastRun  # noqa: F401
from app.models.forecast_model import ForecastModelMeta  # noqa: F401
from app.models.school import Province, School  # noqa: F401
from app.models.student import StudentRecord  # noqa: F401
from app.models.token import RevokedToken  # noqa: F401
from app.models.upload import UploadLog, UploadStaging  # noqa: F401
from app.models.user import User  # noqa: F401
