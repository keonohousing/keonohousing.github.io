# 건오건축 홈페이지

- 홈페이지: 건오건축.com (GitHub Pages)
- 내용 수정: https://app.pagescms.org 에 GitHub 계정으로 로그인 → keonohousing → "홈페이지 내용"
  - 시공 사례 / 완공 사례 추가, 사진 올리기, 전화번호·소개글 수정
  - 저장하면 1~2분 뒤 홈페이지에 반영됩니다.
- 디자인 변경은 Claude에게 요청하세요.

## 검색 노출용 페이지 (자동)
- 관리 화면에서 사례를 저장하면 GitHub Actions가 `tools/build_pages.py`를 실행해
  사례마다 따로 주소가 있는 페이지(`ongoing/`, `works/`, `models/`)와 `sitemap.xml`,
  첫 화면의 글자 내용(`<!--SEO-START-->` ~ `<!--SEO-END-->`)을 다시 만듭니다.
- 이 폴더와 표시 사이 내용은 직접 고치지 마세요. 저장할 때마다 새로 만들어집니다.
