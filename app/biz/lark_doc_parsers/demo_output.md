# 飞书画板解析演示

## 原始数据
- 总节点数: 26
- 文本节点数: 11
- 连接关系数: 14

## 节点详情
- **服务结束** (`o1:36`, composite_shape)
- **线索跟进** (`o1:27`, composite_shape)
- **售后服务** (`o1:35`, composite_shape)
- **成单** (`o1:34`, composite_shape)
- **购买** (`o1:29`, composite_shape)
- **售前沟通** (`o1:33`, composite_shape)
- **推荐/复购** (`o1:32`, composite_shape)
- **使用产品** (`o1:30`, composite_shape)
- **满意？** (`o1:31`, composite_shape)
- **购买意向** (`o1:26`, composite_shape)
- **购买咨询** (`o1:28`, composite_shape)

## 生成的 Mermaid 图表

```mermaid
graph TD
    N0([服务结束])
    N1[线索跟进]
    N2[售后服务]
    N3([成单])
    N4[购买]
    N5[table]
    N6[售前沟通]
    N7([推荐/复购])
    N8[使用产品]
    N9{满意？}
    N10([购买意向])
    N11[购买咨询]
    N9 -- 是 --> N7
    N9 -- 否 --> N2
    N6 --> N3
    N4 --> N8
    N4 --> N3
    N2 --> N0
    N2 --> N8
    N8 --> N9
    N10 --> N1
    N10 --> N11
    N11 --> N4
    N11 --> N6
    N1 --> N6
    N7 --> N0
```
### 表格
| 单元格 | 内容 |
|--------|------|
| 单元格1 | 客户 |
| 单元格2 | 售前 |
| 单元格3 | 售后 |
| 单元格4 |   |
| 单元格5 |   |
| ... | 还有 1 个单元格 |