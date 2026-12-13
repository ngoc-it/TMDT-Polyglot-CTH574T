class DatabaseException(Exception):
    """Loi tong quat ve co so du lieu"""
    pass

class ResourceNotFoundException(DatabaseException):
    """Khong tim thay ban ghi du lieu"""
    pass

class InsufficientInventoryException(DatabaseException):
    """Khong du so luong ton kho"""
    pass

class ConcurrencyConflictException(DatabaseException):
    """Xung dot khoa dong giao dich (Deadlock hoac Lock Timeout)"""
    pass

class ClusterUnavailableException(DatabaseException):
    """Mat ket noi den Node CSDL hoac Quorum that bai"""
    pass
