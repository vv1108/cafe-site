
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "cafes.db"


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    try:
        # 새 테이블 생성
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cafes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kakao_id TEXT UNIQUE,
                name TEXT NOT NULL,
                category TEXT,
                address TEXT,
                latitude REAL,
                longitude REAL,
                phone TEXT,
                place_url TEXT
            )
        """)

        # 현재 테이블 컬럼 확인
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(cafes)"
            ).fetchall()
        }

        # 기존 테이블에 불필요한 컬럼이 있는지 확인
        new_columns = {
            "id",
            "kakao_id",
            "name",
            "category",
            "address",
            "latitude",
            "longitude",
            "phone",
            "place_url"
        }

        if not new_columns.issubset(columns) or columns != new_columns:

            # 기존 테이블을 임시 테이블로 복사
            conn.execute("DROP TABLE IF EXISTS cafes_new")

            conn.execute("""
                CREATE TABLE cafes_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kakao_id TEXT UNIQUE,
                    name TEXT NOT NULL,
                    category TEXT,
                    address TEXT,
                    latitude REAL,
                    longitude REAL,
                    phone TEXT,
                    place_url TEXT
                )
            """)

            # 기존 DB에 실제 존재하는 컬럼만 복사
            copy_columns = [
                "id",
                "kakao_id",
                "name",
                "address",
                "latitude",
                "longitude"
            ]

            optional_columns = [
                "category",
                "phone",
                "place_url"
            ]

            for column in optional_columns:
                if column in columns:
                    copy_columns.append(column)

            column_sql = ", ".join(copy_columns)

            conn.execute(f"""
                INSERT INTO cafes_new ({column_sql})
                SELECT {column_sql}
                FROM cafes
            """)

            # 기존 테이블 교체
            conn.execute("DROP TABLE cafes")
            conn.execute(
                "ALTER TABLE cafes_new RENAME TO cafes"
            )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def save_cafes(cafes):
    conn = get_db()
    saved_count = 0

    try:
        for cafe in cafes:
            conn.execute("""
                INSERT INTO cafes (
                    kakao_id,
                    name,
                    category,
                    address,
                    latitude,
                    longitude,
                    phone,
                    place_url
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(kakao_id)
                DO UPDATE SET
                    name = excluded.name,
                    category = excluded.category,
                    address = excluded.address,
                    latitude = excluded.latitude,
                    longitude = excluded.longitude,
                    phone = excluded.phone,
                    place_url = excluded.place_url
            """, (
                str(cafe["id"]),
                cafe["name"],
                cafe.get("category", ""),
                cafe["address"],
                cafe["lat"],
                cafe["lng"],
                cafe.get("phone", ""),
                cafe.get("link", "")
            ))

            saved_count += 1

        conn.commit()
        return saved_count

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print("카페 데이터베이스 초기화 및 구조 확인 완료!")
