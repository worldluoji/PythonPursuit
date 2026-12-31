# SQLAlchemy 关系查询实例

> 适用版本：Python 3.13 / FastAPI 0.115+ / Pydantic 2.x / SQLAlchemy 2.x | 最后整理：2026-12

🔗 在实现 `GET /articles/{article_id}` 这类端点时，高效查询并加载关联数据，正是数据库ORM（对象关系映射）中的核心概念——**关系（Relationships）** 与**联表查询（或称为“贪婪加载”、“急切加载”）**。

### 核心概念：ORM 关系
在SQLAlchemy等ORM中，您可以在定义数据表模型（如`ArticleModel`， `AuthorModel`）时，声明它们之间的关系。这相当于在数据库层面定义了外键，并在代码层面创建了对象之间的导航属性。

```python
from typing import List
from sqlalchemy import ForeignKey, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload


class Base(DeclarativeBase):
    pass

class AuthorModel(Base):
    __tablename__ = "authors"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String)
    # 定义"一对多"关系的反向引用（可选，但很有用）
    articles: Mapped[List["ArticleModel"]] = relationship(back_populates="author")

class ArticleModel(Base):
    __tablename__ = "articles"
    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(String)
    # 定义外键
    author_id: Mapped[int] = mapped_column(ForeignKey("authors.id"))
    # 定义"多对一"关系，允许通过 `article.author` 访问作者对象
    author: Mapped["AuthorModel"] = relationship(back_populates="articles")
```

### 关键步骤：联表查询（急切加载）
默认情况下，当您查询一篇文章`article`时，ORM可能不会自动加载其关联的`author`对象。如果您后续访问`article.author`，ORM会发起**第二次单独的数据库查询**（这就是著名的 **“N+1查询问题”**，非常低效）。

为了避免这个问题，您需要在初始查询时显式指定关系加载策略，让 ORM 批量预加载关联的作者数据。在 SQLAlchemy 中，常用策略是 `selectinload`（额外发一条 IN 查询批量加载）或 `joinedload`（用 JOIN 一次查询加载）。

```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload

async def get_article(article_id: int, db: AsyncSession = Depends(get_db)):
    # 使用 selectinload 进行急切加载，避免N+1查询
    query = (
        select(ArticleModel)
        .where(ArticleModel.id == article_id)
        .options(selectinload(ArticleModel.author))  # 关键行：告诉ORM一次性加载作者关系
    )
    result = await db.execute(query)  # AsyncSession
    article = result.scalar_one_or_none()
    
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    # 此时，article.author 已经被加载，无需额外查询
    return article
```
`selectinload` 会先查询文章，再发出类似下面的第二条查询批量加载作者（一共 2 条 SQL，而不是 N+1 条）：

```sql
SELECT articles.* FROM articles WHERE articles.id = ?;
SELECT authors.* FROM authors WHERE authors.id IN (?);
```

如果希望只用一条 JOIN 查询，也可以使用 `joinedload(ArticleModel.author)`。

### 完整链路整合
最后，将ORM查询结果（`ArticleModel`实例，其`author`属性已加载）转换为您的Pydantic响应模型`ArticleDetail`：
```python
# 方法1：手动构建（清晰直接）
return ArticleDetail(
    id=article.id,
    content=article.content,
    author=Author(id=article.author.id, name=article.author.name)
)

# 方法2：使用Pydantic的模型验证方法（更自动化，假设使用同步ORM且配置正确）
# return ArticleDetail.model_validate(article)
```

### 总结
因此，高效实现的关键就在于：
1.  **在ORM模型上正确定义关系**（`relationship`）。
2.  **在查询时使用加载策略**（如 `selectinload` / `joinedload`）进行**急切加载**，这是解决 N+1 问题、提升性能的核心。
3.  将加载了完整关系的ORM对象，转换为您为API定义的、嵌套的Pydantic响应模型。
