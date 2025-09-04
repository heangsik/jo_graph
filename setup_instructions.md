# GitHub API 연동 설정 가이드

## 1. GitHub Personal Access Token 생성

1. GitHub에 로그인 후 Settings > Developer settings > Personal access tokens > Tokens (classic) 이동
2. "Generate new token (classic)" 클릭
3. 필요한 권한 선택:
   - `repo`: 전체 repository 접근
   - `pull_requests`: PR 읽기/쓰기
   - `contents`: 파일 내용 읽기
   - `metadata`: repository 메타데이터 읽기
4. 생성된 토큰을 안전한 곳에 저장

## 2. 환경 변수 설정

`.env` 파일에서 다음 값들을 실제 값으로 수정하세요:

```bash
# GitHub API Configuration
GITHUB_TOKEN=your_actual_github_token_here
GITHUB_REPO_OWNER=your_github_username_or_org
GITHUB_REPO_NAME=your_repository_name
```

### 예시:
```bash
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxx
GITHUB_REPO_OWNER=johndoe
GITHUB_REPO_NAME=my-project
```

## 3. 테스트 실행

다음 명령어로 연동 상태를 확인하세요:

```bash
python test_github_integration.py
```

성공적으로 연동되면 다음과 같은 출력을 볼 수 있습니다:

```
🚀 Starting GitHub API integration tests...

🔍 Testing GitHub API connection...
✅ Connected to GitHub API as: your_username
   Rate limit remaining: 4999

🔍 Testing repository access...
✅ Connected to repository: your_username/your_repo
   Description: Your repo description
   Language: Python
   Stars: 10

🔍 Testing pull request access...
✅ Found 2 open pull requests
   Testing with PR #123: Add new feature
   PR has 5 changed files
   3 files are reviewable
   - main.py (modified, 25 changes)
   - utils.py (added, 15 changes)
   - test_main.py (modified, 8 changes)

🎉 Tests completed!
```

## 4. 문제 해결

### 401 Bad credentials 오류
- GitHub token이 올바르지 않거나 만료됨
- 새 토큰을 생성하여 `.env` 파일에 업데이트

### 404 Not Found 오류  
- Repository 이름이 잘못되었거나 접근 권한이 없음
- Repository 소유자와 이름을 확인
- Private repository의 경우 적절한 권한 확인

### Rate limit 초과
- GitHub API는 시간당 5000회 요청 제한
- 잠시 대기 후 다시 시도

## 5. 다음 단계

연동이 완료되면 다음 Phase 2 (정적 분석) 구현을 진행할 수 있습니다:

1. 파일 diff 분석
2. AST 파싱을 통한 문법 검사
3. 코딩 컨벤션 검사
4. 복잡도 계산