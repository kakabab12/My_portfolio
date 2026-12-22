"""상품마다 평균 점수, 리뷰 수, 등급을 보여 준다 (02_review.sql 을 먼저 실행).

실행: DB_PASSWORD=... python 05_review_report.py
"""
import os

import pymysql

SQL = """
SELECT p.product_id, p.name,
       ROUND(AVG(r.score), 1) AS avg_score,
       COUNT(r.review_id)     AS review_count,
       CASE WHEN AVG(r.score) IS NULL THEN NULL ELSE fn_review_grade(ROUND(AVG(r.score))) END AS grade
FROM product p
LEFT JOIN review r ON r.product_id = p.product_id     -- 리뷰가 없는 상품도 나오게
GROUP BY p.product_id, p.name
ORDER BY p.product_id
"""

conn = pymysql.connect(host="127.0.0.1", user=os.environ.get("DB_USER", "root"), password=os.environ["DB_PASSWORD"],
                       db="review_practice", charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor)
with conn, conn.cursor() as cur:
    cur.execute(SQL)
    for r in cur.fetchall():
        print(r["product_id"], r["name"], r["avg_score"] if r["avg_score"] is not None else "-", r["review_count"], r["grade"] or "-")
