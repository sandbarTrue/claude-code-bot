from typing import List, Optional

from pydantic import BaseModel, Field


class CommentReply(BaseModel):
    author_id: str = Field(..., description="Author ID")
    replay_content: Optional[str] = Field(..., description="Replay content")
    replay_time: str = Field(..., description="Replay time")


class Comment(BaseModel):
    comment_id: str = Field(..., description="Comment ID")
    reply_lists: List[CommentReply] = Field(..., description="Reply lists")
