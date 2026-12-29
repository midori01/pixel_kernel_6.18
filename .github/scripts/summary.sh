#!/usr/bin/env bash
# Write the build summary, also for failed builds
set -uo pipefail
cd "$GITHUB_WORKSPACE/work" || exit 0

included=() disabled=()

check() {
  local icon=➖
  [ "$2" = success ] && icon=✅
  [ "$2" = failure ] && icon=❌
  echo "| $icon $1 | ${3:--} |"
}

# component <name> <enabled>
component() {
  [ "$2" = true ] || { disabled+=("$1"); return; }
  awk -F '\t' -v name="$1" '$1 == name { row = "| " name " | " $2 " | " $3 " |" } END { print row ? row : "| " name " | - | - |" }' components.tsv 2>/dev/null
}

# feature <name> <enabled>
feature() {
  if [ "$2" = true ]; then included+=("$1"); else disabled+=("$1"); fi
}

list() {
  [ "$#" -gt 1 ] || return 0
  printf '\n**%s**\n\n' "$1"
  shift
  # Non-breaking spaces keep each name on one line
  printf '`%s` ' "${@// /$'\xc2\xa0'}"
  echo
}

details() {
  [ -s "$2" ] || return 0
  printf '\n<details>\n<summary>%s</summary>\n\n```\n%s\n```\n\n</details>\n' "$1" "$(head -c 20000 "$2")"
}

ksu=false hook=
[ "$VARIANT" = None ] || ksu=true
[ "$VARIANT" = MidoriSU-XX ] && hook=$XX_HOOK_MODE
[ "$VARIANT" = MidoriSU-BK ] && hook=$BK_HOOK_MODE
[ "$ksu" = true ] || USE_SUSFS=false USE_EXTRA_FEATURES=false USE_KSU_DEBUG=false

cached=$(sed -nE 's/^ *Hits:.*\( *([0-9.]+%)\).*/\1/p' ccache.log 2>/dev/null | head -1)
partitions=$(awk '/identical to the prebuilts$/ { n += $2 } END { if (n) print n " modules" }' partitions.log 2>/dev/null)
interface=$(sed -nE 's/^modules: [0-9]+, kernel symbols used: ([0-9]+),.*/\1 symbols/p' modules.log 2>/dev/null)
layouts=$(sed -nE 's/^structures: .* ([0-9]+) in both.*/\1 structures/p' layouts.log 2>/dev/null)

{
  echo "## Kernel $CFG_KERNEL_VERSION · $CFG_DEVICE"
  echo
  if [ "$JOB_STATUS" != success ]; then
    echo "> [!CAUTION]"
    echo "> This build failed and was not packaged. $(cat failure 2>/dev/null)"
  elif [ "$CFG_RELEASE" != "$CFG_TESTED_RELEASE" ]; then
    echo "> [!WARNING]"
    echo "> The drivers of this release are untested, the tested release is \`$CFG_TESTED_RELEASE\`. Back up all partitions before you flash this package."
  fi

  if [ -n "${PACKAGE_URL:-}" ]; then
    contents="Kernel only"
    [ "$PACKAGE_PARTITIONS" = true ] && contents="Kernel and driver partitions"
    echo
    echo "**[$ZIP_NAME]($PACKAGE_URL)**"
    echo
    echo "$(stat -c %s "$ZIP_NAME" | awk '{ printf "%.1f MB", $1 / 1000000 }') · $contents"
    echo
    echo "SHA-256 \`$(sha256sum "$ZIP_NAME" | cut -d' ' -f1)\`"
  fi

  echo
  echo "### Checks"
  echo
  echo "| Check | Result |"
  echo "| :--- | :--- |"
  check "Driver partitions" "$PARTITIONS_RESULT" "$partitions"
  check "Compilation" "$COMPILE_RESULT" "${COMPILE_TIME:-}${cached:+ · $cached cached}"
  check "Driver interface" "$MODULES_RESULT" "$interface"
  check "Structure layouts" "$LAYOUTS_RESULT" "$layouts"

  echo
  echo "### Features"
  echo
  echo "| Component | Version | Updated |"
  echo "| :--- | :--- | :--- |"
  [ "$ksu" = false ] || component "$VARIANT" true
  component "MidoriSU Extra" "$USE_EXTRA_FEATURES"
  component "SUSFS" "$USE_SUSFS"
  component "Re:Kernel" "$USE_REKERNEL"
  component "Re:Kernel-X" "$USE_REKERNEL"
  component "VPNHide Next" "$USE_VPNHIDE"
  component "NoMount" "$USE_NOMOUNT"
  component "fgetpriority" "$USE_FGETPRIORITY"
  feature "CVE-2024-43093 Fix" "$USE_UNICODE_FIX"
  feature "FUSE-BPF Leak Fix" "$USE_FUSE_BPF_FIX"
  feature "RKP vb_state Green" "$USE_RKPVB"
  feature "Droidspaces & NTSync" "$USE_DROIDSPACES"
  feature "ADIOS I/O Scheduler" "$USE_ADIOS"
  feature "TCP BBRv1 / BBRv3" true
  feature "IPSET & Enhanced NAT" true
  feature "KernelSU Debug" "$USE_KSU_DEBUG"
  list "Included" "${included[@]}"
  list "Not included" "${disabled[@]}"

  echo
  echo "### Build"
  echo
  echo "| Name | \`$CFG_KERNEL_VERSION${KERNEL_NAME:-}\` |"
  echo "| :--- | :--- |"
  [ -z "$hook" ] || echo "| Hook | ${hook^} |"
  echo "| Drivers | GrapheneOS $CFG_RELEASE |"
  echo "| Source | [\`${CFG_KERNEL_COMMIT:0:12}\`](https://github.com/$CFG_KERNEL_REPO/commit/$CFG_KERNEL_COMMIT) |"
  echo "| Compiler | Clang $CFG_CLANG_VERSION · Rust $CFG_RUST_VERSION |"
  echo "| Time | ${KBUILD_BUILD_TIMESTAMP:--} |"
  echo "| Builder | ${KBUILD_BUILD_USER:-}@${KBUILD_BUILD_HOST:-} |"

  if [ "$JOB_STATUS" != success ]; then
    grep -hE 'error:|undefined symbol|\*\*\* \[' build.log > errors.log 2>/dev/null
    details "Compiler errors" errors.log
    [ "$PARTITIONS_RESULT" = failure ] && details "Driver partition report" partitions.log
    [ "$MODULES_RESULT" = failure ] && details "Driver interface report" modules.log
    [ "$LAYOUTS_RESULT" = failure ] && details "Structure layout report" layouts.log
  fi
  details "Config changes against the prebuilt kernel" config.diff
} >> "$GITHUB_STEP_SUMMARY"
