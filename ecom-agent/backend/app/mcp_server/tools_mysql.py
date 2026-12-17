"""SQL工具复用只读连接、校验和最多一次修复。"""
from app.services import nl2sql_service


def query_mysql(question: str) -> dict:
    # 单独标记执行失败，使客户端仍能按既有统计失败分支处理；
    # 其余业务性拒绝（校验未通过/模型判定不支持）也返回结构化失败，
    # 不再作为 MCP 异常抛出让前端看到“MCP工具调用失败”。
    try:
        sql, rows, truncated = nl2sql_service.query_by_question(question)
        return {"ok": True, "sql": sql, "rows": rows, "truncated": truncated}
    except nl2sql_service.QueryExecutionError:
        return {"ok": False, "error_type": "query_execution", "error": "SQL修复后仍执行失败"}
    except ValueError as exc:
        return {"ok": False, "error_type": "query_rejected", "error": str(exc)}
