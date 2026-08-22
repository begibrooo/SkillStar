class SkillStarException(Exception):
    """Base exception for all SkillStar application errors."""
    pass

class DatabaseConnectionError(SkillStarException):
    """Raised when the database connection fails."""
    pass

class UserNotFoundError(SkillStarException):
    """Raised when a requested student/user is not found."""
    pass

class UnauthorizedError(SkillStarException):
    """Raised when a user attempts an action they are not permitted to perform."""
    pass
