# 11 SQL Agent 与数据库工具

## 做什么

先用固定参数化查询工具回答用户自己的统计问题；之后在只读账号和严格限制下练习 SQL Agent。

## 技术

SQL SELECT/JOIN/GROUP BY、SQLAlchemy、只读数据库角色、查询超时和行数上限。

## 命令

```bash
docker exec -it <postgres容器名> psql -U <管理员用户> -d <数据库名>
```

在 psql 执行只读角色授权（先按实际表名配置）。Agent 起步只调用预定义查询，不执行模型自由生成的 SQL。拒绝写语句、未知表、超时和过量结果。参考路线 `11_SQLAgent与数据库工具.md`。
