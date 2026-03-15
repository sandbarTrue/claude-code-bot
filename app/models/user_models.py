"""
用户相关数据模型
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class UserInfo(BaseModel):
    """用户基本信息模型"""

    user_id: str = Field(..., description="用户ID")
    name: str = Field(..., description="用户姓名")
    email: Optional[str] = Field(None, description="用户邮箱")
    mobile: Optional[str] = Field(None, description="手机号")
    avatar_url: Optional[str] = Field(None, description="头像URL")
    department_ids: Optional[List[str]] = Field(
        default_factory=list, description="部门ID列表"
    )
    status: Optional[int] = Field(None, description="用户状态")
    created_at: Optional[datetime] = Field(None, description="创建时间")
    updated_at: Optional[datetime] = Field(None, description="更新时间")


class UserCacheEntry(BaseModel):
    """用户缓存实体"""

    user_info: UserInfo
    cached_at: datetime = Field(default_factory=datetime.now)
    access_count: int = Field(default=1, description="访问次数")

    def is_expired(self, ttl_seconds: int = 3600) -> bool:
        """检查缓存是否过期"""
        import time

        return (datetime.now() - self.cached_at).total_seconds() > ttl_seconds


class BatchUserRequest(BaseModel):
    """批量查询用户请求"""

    user_ids: List[str] = Field(..., description="用户ID列表", max_items=50)


class BatchUserResponse(BaseModel):
    """批量查询用户响应"""

    users: List[UserInfo] = Field(default_factory=list, description="用户信息列表")
    failed_user_ids: List[str] = Field(
        default_factory=list, description="查询失败的用户ID"
    )
    total_count: int = Field(0, description="总数量")
    success_count: int = Field(0, description="成功数量")


class UserApiResponse(BaseModel):
    """飞书用户API响应包装"""

    code: int = Field(..., description="响应码")
    msg: str = Field(..., description="响应消息")
    data: Optional[Dict[str, Any]] = Field(None, description="响应数据")

    def is_success(self) -> bool:
        """检查是否成功"""
        return self.code == 0


class UserResolutionConfig(BaseModel):
    """用户解析配置"""

    cache_ttl: int = Field(3600, description="缓存过期时间（秒）")
    cache_max_size: int = Field(1000, description="缓存最大数量")
    show_email: bool = Field(False, description="是否显示邮箱")


class UserMentionDisplay(BaseModel):
    """用户艾特显示格式"""

    display_name: str = Field(..., description="显示名称")
    user_id: str = Field(..., description="原始用户ID")
    email: Optional[str] = Field(None, description="邮箱（可选）")

    def to_mention_text(self, show_email: bool = False) -> str:
        """转换为艾特文本"""
        if show_email and self.email:
            return f"@{self.display_name}({self.email})"
        return f"@{self.display_name}"
