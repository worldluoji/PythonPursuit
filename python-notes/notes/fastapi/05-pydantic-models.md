# Pydantic 模型设计实例

> 适用版本：Python 3.13 / FastAPI 0.115+ / Pydantic 2.x | 最后整理：2026-12

假设您正在用FastAPI设计一个博客平台的API。您已经定义了Author模型（包含id、name）和Article模型（包含id、title、content）。现在，您需要创建一个“发布新文章”的端点，请求体需要包含文章内容，并关联一个作者（通过作者ID）。同时，另一个“获取文章详情”的端点，返回的文章信息中需要嵌套完整的作者对象（而不仅仅是ID）。您会如何设计这两个不同的Pydantic模型（例如ArticleCreate和ArticleDetail）来优雅地满足这两种需求？

设计可以具体化为以下两个Pydantic模型：

```python
from pydantic import BaseModel, ConfigDict

# 作者模型
class Author(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str

# 用于创建文章的请求模型
class ArticleCreate(BaseModel):
    content: str
    author_id: int  # 创建时，客户端通常只提供关联作者的ID

# 用于返回文章详情的响应模型
class ArticleDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
    # 关键嵌套：这里不是 author_id，而是完整的 Author 对象
    author: Author
```

### 设计精妙之处解析

1.  **`ArticleCreate` (输入模型)**：
    *   **最小化与明确性**：它只包含创建一篇文章所必需的**最小数据集**。客户端无需（也不应该）传递文章`id`（这通常由数据库自动生成），也无需传递完整的作者对象（那会过于沉重且可能不安全）。
    *   **扁平化结构**：使用`author_id`建立关联，这是一种高效、标准的做法，直接对应数据库的外键关系。

2.  **`ArticleDetail` (输出模型)**：
    *   **信息丰富与便捷性**：它返回了客户端**消费数据时最需要的完整信息**。前端在展示文章详情页时，很可能需要同时显示作者的名字，嵌套完整的`Author`对象避免了客户端需要额外再发起一次请求来获取作者详情，**极大地提升了性能与开发体验**。
    *   **嵌套的强大**：这里的`author: Author`正是“嵌套模型”的核心价值体现。它不仅仅是一个ID，而是一个具有自身结构（`id`, `name`）的完整对象。

### 在FastAPI中的完整应用示例
结合路径操作，这两个模型的使用将如下所示：

```python
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
# 假设有一些数据库模型和获取会话的依赖

app = FastAPI()

# POST 创建文章：使用 ArticleCreate 作为请求体
@app.post("/articles/", response_model=ArticleDetail)  # 注意：创建成功后，返回的是详情模型
async def create_article(
    article_in: ArticleCreate,
    db: Session = Depends(get_db)
):
    # 1. 验证 author_id 对应的作者是否存在
    from sqlalchemy import select
    author = db.scalar(select(AuthorModel).where(AuthorModel.id == article_in.author_id))
    if not author:
        raise HTTPException(status_code=404, detail="Author not found")
    
    # 2. 创建文章记录 (伪代码)
    db_article = ArticleModel(content=article_in.content, author_id=article_in.author_id)
    db.add(db_article)
    db.commit()
    db.refresh(db_article)
    
    # 3. 构造返回数据，将数据库对象转换为 Pydantic 的 ArticleDetail 模型
    # 这里需要手动或使用工具将 author 数据关联起来
    return ArticleDetail(
        id=db_article.id,
        content=db_article.content,
        author=Author.model_validate(author)  # Pydantic v2：从 ORM 对象验证
    )

# GET 获取文章详情：直接使用 ArticleDetail 作为响应模型
@app.get("/articles/{article_id}", response_model=ArticleDetail)
async def get_article(article_id: int, db: Session = Depends(get_db)):
    article = db.scalar(select(ArticleModel).where(ArticleModel.id == article_id))
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    # 假设 article 对象已经通过ORM关系加载了 author 属性
    return ArticleDetail.model_validate(article)
```

### 进阶技巧：模型继承以减少重复
您可能会注意到`ArticleCreate`和`ArticleDetail`有共同的`content`字段。我们可以使用**模型继承**来进一步优化，提升代码的**DRY**（Don’t Repeat Yourself）原则。

```python
# 基础的文章模型，包含所有字段
class ArticleBase(BaseModel):
    content: str

# 创建模型继承基础模型，并添加创建时特有的字段
class ArticleCreate(ArticleBase):
    author_id: int

# 详情模型继承基础模型，并添加详情特有的字段和嵌套
class ArticleDetail(ArticleBase):
    id: int
    author: Author
```

这种 **“输入模型”与“输出模型”分离** 的模式，是构建清晰、健壮且易于演进的API系统的关键。