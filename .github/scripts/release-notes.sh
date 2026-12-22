#!/usr/bin/env bash
# Print the CHANGELOG.md section of the given version (without its heading).
# Fail if the section is missing, still marked Unreleased, or empty.
set -euo pipefail

version="${1:?usage: release-notes.sh <version> [changelog]}"
changelog="${2:-CHANGELOG.md}"

heading="$(grep -m1 -F "## [${version}]" "${changelog}" || true)"
if [ -z "${heading}" ]; then
  echo "${changelog} has no '## [${version}]' section" >&2
  exit 1
fi
if ! [[ "${heading}" =~ ^"## [${version}] - "[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
  echo "Set the release date in ${changelog}: expected '## [${version}] - YYYY-MM-DD', found '${heading}'" >&2
  exit 1
fi

notes="$(awk -v heading="${heading}" '
  $0 == heading { found = 1; next }
  found && /^## / { exit }
  found { print }
' "${changelog}" | sed -e '/./,$!d' | sed -e ':a' -e '/^\n*$/{$d;N;ba' -e '}')"

if [ -z "${notes//[[:space:]]/}" ]; then
  echo "The '## [${version}]' section of ${changelog} is empty" >&2
  exit 1
fi
printf '%s\n' "${notes}"
