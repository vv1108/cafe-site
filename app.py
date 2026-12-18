import os
import json
import urllib.parse
import urllib.request
import urllib.error

from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

from database import get_db, init_db, save_cafes

import hmac
import math
from functools import wraps

from flask import abort


# ==========================================
# 1. 기본 경로 및 환경변수 설정
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

GWANGJU = (35.1595, 126.8526)


# ==========================================
# 2. Flask 서버 생성
# ==========================================

STATIC_DIR = BASE_DIR / "static"

app = Flask(
    __name__,
    static_folder=str(STATIC_DIR),
    static_url_path="/static"
)


# ==========================================
# 3. SQLite 데이터베이스 초기화
# ==========================================

with app.app_context():
    init_db()


def nullable_bool(value):
    if value is None:
        return None
    return bool(value)


# ==========================================
# 4. API 키 설정 확인
# ==========================================

def check_api_keys():

    rest_key = os.getenv(
        "KAKAO_REST_API_KEY", ""
    ).strip()

    javascript_key = os.getenv(
        "KAKAO_JAVASCRIPT_KEY", ""
    ).strip()

    print("\n===================================")
    print("카페맛집모여 서버 설정 확인")
    print("===================================")

    print(
        "카카오 REST API 키:",
        "설정됨" if rest_key else "설정되지 않음"
    )

    print(
        "카카오 JavaScript 키:",
        "설정됨" if javascript_key else "설정되지 않음"
    )

    print("SQLite 데이터베이스: 초기화 완료")
    print("===================================\n")


# ==========================================
# 5. 메인 페이지
# ==========================================

@app.get("/")
def home():

    return send_from_directory(
        str(BASE_DIR),
        "index.html"
    )


# ==========================================
# 6. 카카오맵 JavaScript API 설정
# ==========================================

@app.get("/api/config")
def config():

    javascript_key = os.getenv(
        "KAKAO_JAVASCRIPT_KEY", ""
    ).strip()

    return jsonify({
        "mapKey": javascript_key
    })


# ==========================================
# 7. 카카오맵 카페 검색 API
# ==========================================

@app.get("/api/cafes")
def cafes():

    # --------------------------------------
    # REST API 키 확인
    # --------------------------------------

    key = os.getenv(
        "KAKAO_REST_API_KEY", ""
    ).strip()

    if not key:

        return jsonify({
            "error": "KAKAO_REST_API_KEY가 설정되지 않았습니다."
        }), 503

    # --------------------------------------
    # 검색 조건 확인
    # --------------------------------------

    try:

        lat = float(
            request.args.get("lat", GWANGJU[0])
        )

        lng = float(
            request.args.get("lng", GWANGJU[1])
        )

        radius = int(
            request.args.get("radius", 2000)
        )

        page = int(
            request.args.get("page", 1)
        )

        if not (
            -90 <= lat <= 90
            and -180 <= lng <= 180
            and 100 <= radius <= 20000
            and 1 <= page <= 45
        ):
            raise ValueError()

    except (ValueError, TypeError):

        return jsonify({
            "error": "위치, 반경 또는 페이지 값이 올바르지 않습니다."
        }), 400

    # --------------------------------------
    # 검색어 처리
    # --------------------------------------

    query = request.args.get(
        "query", ""
    ).strip()[:80]

    params = {
        "x": lng,
        "y": lat,
        "radius": radius,
        "size": 15,
        "page": page,
        "sort": "distance"
    }

    if query:

        endpoint = "keyword"

        params.update({
            "query": query,
            "category_group_code": "CE7"
        })

    else:

        endpoint = "category"

        params.update({
            "category_group_code": "CE7"
        })

    # --------------------------------------
    # 카카오 API 요청 URL 생성
    # --------------------------------------

    url = (
        f"https://dapi.kakao.com/v2/local/search/"
        f"{endpoint}.json?"
        + urllib.parse.urlencode(params)
    )

    # --------------------------------------
    # 카카오 REST API 인증
    # --------------------------------------

    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"KakaoAK {key}"
        }
    )

    # --------------------------------------
    # 카카오 API 호출
    # --------------------------------------

    try:

        with urllib.request.urlopen(
            req,
            timeout=12
        ) as response:

            data = json.load(response)

    except urllib.error.HTTPError as exc:

        error_body = exc.read().decode(
            "utf-8",
            errors="replace"
        )

        app.logger.error(
            "카카오 API 오류 (%s): %s",
            exc.code,
            error_body
        )

        return jsonify({
            "error": "카카오 API 요청 실패",
            "status": exc.code,
            "message": "VS Code 터미널에서 상세 오류를 확인하세요."
        }), 502

    except (
        urllib.error.URLError,
        ValueError,
        TimeoutError
    ):

        app.logger.exception(
            "카카오 API 연결 실패"
        )

        return jsonify({
            "error": "카카오 API에 연결할 수 없습니다."
        }), 502

    
    # ======================================
    # 8. 카카오 검색 결과 정리
    # ======================================

    results = []

    for c in data.get("documents", []):

        try:
            cafe = {
                "id": str(c["id"]),
                "name": c["place_name"],
                "category": c.get("category_name", ""),
                "lat": float(c["y"]),
                "lng": float(c["x"]),
                "address": (
                    c.get("road_address_name")
                    or c.get("address_name", "")
                ),
                "phone": c.get("phone", ""),
                "link": c.get("place_url", ""),
                "distance": c.get("distance", "")
            }

            results.append(cafe)

        except (KeyError, ValueError, TypeError):
            continue

    # ======================================
    # 9. SQLite 카페 정보 자동 저장
    # ======================================

    try:
        saved_count = save_cafes(results)

        app.logger.info(
            "SQLite 카페 저장 완료: %s건 처리",
            saved_count
        )

    except Exception:
        app.logger.exception(
            "SQLite 카페 저장 실패"
        )

        return jsonify({
            "error": "카페 정보를 데이터베이스에 저장하지 못했습니다."
        }), 500

    # ======================================
    # 10. 검색 결과 반환
    # ======================================

    return jsonify({
        "items": results,
        "hasMore": not data.get(
            "meta", {}
        ).get("is_end", True),
        "page": page
    })


# ==========================================
# 12. SQLite 카페 상세 정보 조회 API
# ==========================================

@app.get("/api/cafes/<kakao_id>/details")
def get_cafe_details(kakao_id):

    conn = get_db()

    try:

        cafe = conn.execute(
            """
            SELECT
                kakao_id,
                name,
                address,
                latitude,
                longitude,
                open_time,
                close_time,
                all_day,
                delivery,
                takeout,
                reservation,
                new_cafe,
                blue_ribbon,
                quiet,
                seats,
                image_url
            FROM cafes
            WHERE kakao_id = ?
            """,
            (kakao_id,)
        ).fetchone()

        if cafe is None:

            return jsonify({
                "success": False,
                "message": "등록된 카페 상세 정보가 없습니다."
            }), 404

        return jsonify({
            "success": True,
            "cafe": dict(cafe)
        }), 200

    except Exception:

        app.logger.exception(
            "카페 상세 정보 조회 실패"
        )

        return jsonify({
            "success": False,
            "message": "카페 정보를 조회하는 중 오류가 발생했습니다."
        }), 500

    finally:
        conn.close()


# ==========================================
# SQLite 저장 카페 목록 조회 API
# ==========================================

@app.get("/api/saved-cafes")
def get_saved_cafes():

    conn = get_db()

    try:
        cafes = conn.execute("""
            SELECT
                kakao_id,
                name,
                category,
                address,
                latitude,
                longitude,
                phone,
                place_url
            FROM cafes
            ORDER BY id DESC
        """).fetchall()

        results = [
            dict(cafe)
            for cafe in cafes
        ]

        return jsonify({
            "success": True,
            "count": len(results),
            "cafes": results
        })

    except Exception:
        app.logger.exception(
            "저장된 카페 목록 조회 실패"
        )

        return jsonify({
            "success": False,
            "message": "저장된 카페를 조회할 수 없습니다."
        }), 500

    finally:
        conn.close()


# ==========================================
# 관리자 인증
# ==========================================

def admin_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        admin_password = os.getenv(
            "ADMIN_PASSWORD", ""
        )

        provided_password = request.headers.get(
            "X-Admin-Password", ""
        )

        if not admin_password:
            return jsonify({
                "error": "관리자 비밀번호가 설정되지 않았습니다."
            }), 503

        if not hmac.compare_digest(
            provided_password,
            admin_password
        ):
            return jsonify({
                "error": "관리자 인증에 실패했습니다."
            }), 401

        return func(*args, **kwargs)

    return wrapper


# ==========================================
# 관리자 페이지
# ==========================================

@app.get("/admin")
def admin_page():

    return send_from_directory(
        str(BASE_DIR),
        "admin.html"
    )


# ==========================================
# 관리자 카페 목록 조회
# ==========================================

@app.get("/api/admin/cafes")
@admin_required
def admin_cafes():

    keyword = request.args.get(
        "keyword", ""
    ).strip()

    conn = get_db()

    try:
        rows = conn.execute("""
            SELECT
                kakao_id,
                name,
                category,
                address,
                latitude,
                longitude,
                phone,
                place_url
            FROM cafes
            WHERE name LIKE ?
            ORDER BY name ASC
            LIMIT 100
        """, (f"%{keyword}%",)).fetchall()

        results = [
            dict(row)
            for row in rows
        ]

        return jsonify({
            "success": True,
            "count": len(results),
            "cafes": results
        })

    except Exception:
        app.logger.exception(
            "관리자 카페 목록 조회 실패"
        )

        return jsonify({
            "success": False,
            "message": "카페 목록을 조회할 수 없습니다."
        }), 500

    finally:
        conn.close()




# ==========================================
# 관리자 카페 정보 수정
# ==========================================

@app.put("/api/admin/cafes/<kakao_id>")
@admin_required
def update_cafe(kakao_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "올바른 JSON 데이터를 입력하세요."
        }), 400

    # 수정 가능한 필드만 허용
    allowed_fields = {
        "open_time",
        "close_time",
        "all_day",
        "delivery",
        "takeout",
        "reservation",
        "new_cafe",
        "blue_ribbon",
        "quiet",
        "seats",
        "image_url"
    }

    updates = {}

    boolean_fields = {
        "all_day",
        "delivery",
        "takeout",
        "reservation",
        "new_cafe",
        "blue_ribbon",
        "quiet"
    }

    for field, value in data.items():

        if field not in allowed_fields:
            continue

        if field in boolean_fields:

            if value is None:
                updates[field] = None

            elif type(value) is bool:
                updates[field] = int(value)

            else:
                return jsonify({
                    "error": f"{field} 값은 true, false 또는 null이어야 합니다."
                }), 400

        elif field in {"open_time", "close_time"}:

            if value in ("", None):
                updates[field] = None

            elif (
                isinstance(value, str)
                and len(value) == 5
                and value[2] == ":"
            ):

                try:
                    hour, minute = map(
                        int,
                        value.split(":")
                    )

                    if not (
                        0 <= hour <= 23
                        and 0 <= minute <= 59
                    ):
                        raise ValueError()

                except ValueError:
                    return jsonify({
                        "error": "영업시간은 HH:MM 형식이어야 합니다."
                    }), 400

                updates[field] = value

            else:
                return jsonify({
                    "error": "영업시간 형식이 올바르지 않습니다."
                }), 400

        elif field == "seats":

            if value in ("", None):
                updates[field] = None

            elif (
                type(value) is int
                and 0 <= value <= 10000
            ):
                updates[field] = value

            else:
                return jsonify({
                    "error": "좌석 수는 0~10000 사이의 정수여야 합니다."
                }), 400

        elif field == "image_url":

            if value in ("", None):
                updates[field] = None

            elif (
                isinstance(value, str)
                and len(value) <= 2000
                and value.startswith("https://")
            ):
                updates[field] = value

            else:
                return jsonify({
                    "error": "이미지 URL은 https:// 주소여야 합니다."
                }), 400

    if not updates:
        return jsonify({
            "error": "수정할 정보가 없습니다."
        }), 400

    conn = get_db()

    try:

        columns = ", ".join(
            f"{field} = ?"
            for field in updates
        )

        values = list(updates.values())

        values.append(kakao_id)

        cursor = conn.execute(
            f"""
            UPDATE cafes
            SET {columns}
            WHERE kakao_id = ?
            """,
            values
        )

        if cursor.rowcount == 0:
            conn.rollback()

            return jsonify({
                "error": "해당 카페가 데이터베이스에 없습니다."
            }), 404

        # 저장 전 실제 DB 반영값 확인
        saved = conn.execute(
            "SELECT all_day FROM cafes WHERE kakao_id = ?",
            (kakao_id,)
        ).fetchone()

        print("전송된 데이터:", data)
        print("DB 저장할 데이터:", updates)
        print("실제 저장된 all_day:", saved["all_day"])
        print("사용 중인 DB 경로:", conn.execute(
            "PRAGMA database_list"
        ).fetchall()[0]["file"])

        conn.commit()

        check_saved = conn.execute(
            "SELECT all_day FROM cafes WHERE kakao_id = ?",
            (kakao_id,)
        ).fetchone()

        print("커밋 후 DB 값:", check_saved["all_day"])
        print("커밋 후 DB 경로:", conn.execute(
            "PRAGMA database_list"
        ).fetchone()["file"])

        return jsonify({
            "success": True,
            "message": "카페 정보가 저장되었습니다."
        })

    except Exception:

        conn.rollback()

        app.logger.exception(
            "관리자 카페 정보 수정 실패"
        )

        return jsonify({
            "error": "카페 정보 저장 중 오류가 발생했습니다."
        }), 500

    finally:
        conn.close()

# ==========================================
# 13. Flask 서버 실행
# ==========================================

if __name__ == "__main__":

    check_api_keys()

    app.run(
        debug=True,
        port=5000
    )