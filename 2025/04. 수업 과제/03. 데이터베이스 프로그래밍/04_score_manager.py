"""학생 점수를 MySQL에 저장하고, 지우고, 보는 메뉴 프로그램.

준비: pip install pymysql
     CREATE TABLE score (name VARCHAR(50) PRIMARY KEY, kor INT, eng INT, math INT);
실행: DB_PASSWORD=... DB_NAME=... python 04_score_manager.py
"""
import os

import pymysql


def save(cur, name, kor, eng, math):
    """이름이 있으면 고치고, 없으면 새로 넣는다."""
    cur.execute("SELECT name FROM score WHERE name=%s", (name,))
    if cur.fetchone():
        cur.execute("UPDATE score SET kor=%s, eng=%s, math=%s WHERE name=%s", (kor, eng, math, name))
    else:
        cur.execute("INSERT INTO score (name, kor, eng, math) VALUES (%s, %s, %s, %s)", (name, kor, eng, math))


def delete(cur, name):
    cur.execute("DELETE FROM score WHERE name=%s", (name,))


def show(cur):
    cur.execute("SELECT name, kor, eng, math, kor+eng+math, ROUND((kor+eng+math)/3.0, 1) FROM score ORDER BY name")
    print("이름 국어 영어 수학 총점 평균")
    for row in cur.fetchall():
        print(*row)


def main():
    conn = pymysql.connect(host="127.0.0.1", user=os.environ.get("DB_USER", "root"),
                           password=os.environ["DB_PASSWORD"], db=os.environ["DB_NAME"],
                           charset="utf8mb4", autocommit=True)
    cur = conn.cursor()
    try:
        while True:
            print("\n1. 점수 저장\n2. 점수 삭제\n3. 점수 조회\n4. 종료")
            n = input("번호: ").strip()
            if n == "1":
                name = input("학생 이름: ").strip()
                save(cur, name, *(int(input(f"{s} 점수: ")) for s in ("국어", "영어", "수학")))
            elif n == "2":
                delete(cur, input("학생 이름: ").strip())
            elif n == "3":
                show(cur)
            elif n == "4":
                break
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
