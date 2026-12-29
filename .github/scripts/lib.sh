# Helpers shared by the build steps, sourced from the kernel source directory
PATCHES="$GITHUB_WORKSPACE/.github/patches"
WORK="$GITHUB_WORKSPACE/work"

fail() {
  echo "::error::$*"
  echo "$*" > "$WORK/failure"
  exit 1
}

# apply_patch <name> [fuzz]
apply_patch() {
  patch --batch --forward --fuzz="${2:-0}" -p1 < "$PATCHES/$1.patch" || fail "Patch $1 does not apply"
}

# apply_ksu_patch <ref>: a commit of midori01/KernelSU
apply_ksu_patch() {
  curl -sSfL --retry 5 --retry-all-errors --retry-delay 10 -o "$RUNNER_TEMP/ksu.patch" "https://github.com/midori01/KernelSU/commit/$1.patch"
  patch --batch -p1 -d KernelSU < "$RUNNER_TEMP/ksu.patch" || fail "KernelSU patch $1 does not apply"
}

# checkout_latest_tag <url> <directory>: sets TAG
checkout_latest_tag() {
  git clone -q --filter=blob:none "$1" "$2"
  TAG=$(git -C "$2" describe --tags "$(git -C "$2" rev-list --tags -n 1)")
  git -C "$2" checkout -q "tags/$TAG"
}

# add_kconfig <Kconfig> <source>: before the last endmenu
add_kconfig() {
  local line
  line=$(grep -n '^endmenu' "$1" | tail -1 | cut -d: -f1)
  sed -i "${line}i source \"$2\"" "$1"
}

# record <component> <directory> <commit URL prefix> <version>: for the build summary
record() {
  printf '%s\t[%s](%s%s)\t%s\n' "$1" "$4" "$3" "$(git -C "$2" rev-parse HEAD)" "$(git -C "$2" log -1 --format=%cd --date=format:"%Y-%m-%d %H:%M %z")" >> "$WORK/components.tsv"
}
