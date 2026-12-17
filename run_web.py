"""
종가 베팅 모니터링 웹 서버 실행 스크립트

사용법:
  python run_web.py                         # 기본 (0.0.0.0:8000)
  python run_web.py --port 9000             # 포트 변경
  python run_web.py --host 127.0.0.1       # localhost only
  python run_web.py --no-reload            # 자동 재시작 비활성화 (운영)
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    parser = argparse.ArgumentParser(description='종가 베팅 모니터링 웹 서버')
    parser.add_argument('--host',      default='0.0.0.0',  help='바인드 호스트 (기본: 0.0.0.0)')
    parser.add_argument('--port',      default=8000, type=int, help='포트 번호 (기본: 8000)')
    parser.add_argument('--no-reload', action='store_true',  help='파일 변경 시 자동 재시작 비활성화')
    parser.add_argument('--log-level', default='info',
                        choices=['debug', 'info', 'warning', 'error'],
                        help='로그 레벨 (기본: info)')
    args = parser.parse_args()

    try:
        import uvicorn
    except ImportError:
        print("[오류] uvicorn이 설치되지 않았습니다.")
        print("  pip install uvicorn[standard]")
        sys.exit(1)

    try:
        import fastapi  # noqa: F401
    except ImportError:
        print("[오류] fastapi가 설치되지 않았습니다.")
        print("  pip install fastapi")
        sys.exit(1)

    reload = not args.no_reload

    print("=" * 55)
    print("  종가 베팅 모니터링 웹 서버")
    print("=" * 55)
    print(f"  주소  : http://{args.host}:{args.port}")
    print(f"  재시작: {'활성화' if reload else '비활성화'}")
    print(f"  로그  : {args.log_level.upper()}")
    print("  종료  : Ctrl+C")
    print("=" * 55)

    uvicorn.run(
        "web.app:app",
        host=args.host,
        port=args.port,
        reload=reload,
        log_level=args.log_level,
    )


if __name__ == "__main__":
    main()
