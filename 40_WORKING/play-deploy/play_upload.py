#!/usr/bin/env python3
"""Play 내부 테스트 자동 업로드 (Digitopia 앱 공용)

사용: python3 play_upload.py <패키지> <AAB 경로> [트랙=internal] [출시노트]
예:   python3 play_upload.py com.digitopia.vault app/build/outputs/bundle/release/app-release.aab

- 키: ~/Digitopia-keys/play-publisher-service-account.json (GitHub 금지, 규칙 8)
- 서비스 계정 play-publisher@digitopia-vault.iam.gserviceaccount.com 에
  Play Console > 사용자 및 권한 에서 앱별 '앱을 테스트 트랙으로 출시' 권한이 있어야 함
- 순서: edit 열기 → AAB 업로드 → 트랙에 새 버전 지정(완료) → commit
"""
import os, sys, warnings
warnings.filterwarnings("ignore")
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

KEY = os.path.expanduser("~/Digitopia-keys/play-publisher-service-account.json")

def main():
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    pkg, aab = sys.argv[1], sys.argv[2]
    track = sys.argv[3] if len(sys.argv) > 3 else "internal"
    notes = sys.argv[4] if len(sys.argv) > 4 else ""
    cred = service_account.Credentials.from_service_account_file(
        KEY, scopes=["https://www.googleapis.com/auth/androidpublisher"])
    api = build("androidpublisher", "v3", credentials=cred, cache_discovery=False)
    edits = api.edits()
    eid = edits.insert(packageName=pkg, body={}).execute()["id"]
    print(f"[1/3] 업로드 중: {os.path.basename(aab)}")
    b = edits.bundles().upload(packageName=pkg, editId=eid,
        media_body=MediaFileUpload(aab, mimetype="application/octet-stream", resumable=True)).execute()
    vc = b["versionCode"]
    rel = {"versionCodes": [str(vc)], "status": "completed"}
    if notes:
        rel["releaseNotes"] = [{"language": "ko-KR", "text": notes}]
    edits.tracks().update(packageName=pkg, editId=eid, track=track,
        body={"track": track, "releases": [rel]}).execute()
    print(f"[2/3] {track} 트랙에 versionCode {vc} 지정")
    edits.commit(packageName=pkg, editId=eid).execute()
    print(f"[3/3] 출시 완료: {pkg} versionCode {vc} → {track}")

if __name__ == "__main__":
    main()
