#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -uo pipefail

check() {
  local icon=➖
  [ "$2" = success ] && icon=✅
  [ "$2" = failure ] && icon=❌
  echo "| $icon $1 | ${3:--} |"
}

enabled() {
  grep -Eq "^CONFIG_$1=[ym]$" out/.config 2>/dev/null
}

component() {
  enabled "$2" || { disabled+=("$1"); return; }
  local version
  version=$(sed -nE "s/.*$4[=[:space:]]+\"?([^\"[:space:]]+).*/\1/p" "$3" | head -1)
  echo "| $1 | $version | [\`$3\`]($repo/blob/$GITHUB_SHA/$3) |"
}

feature() {
  if enabled "$2"; then included+=("$1"); else disabled+=("$1"); fi
}

list() {
  [ "$#" -gt 1 ] || return 0
  printf '\n**%s**\n\n' "$1"
  shift
  printf '`%s` ' "${@// /$'\xc2\xa0'}"
  echo
}

details() {
  [ -s "$2" ] || return 0
  printf '\n<details>\n<summary>%s</summary>\n\n```\n%s\n```\n\n</details>\n' "$1" "$(head -c 20000 "$2")"
}

repo="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY"
clang=$(sed -nE 's/^CLANG_VERSION="(.*)"/\1/p' bazel/constants.scl)
rust=$(sed -nE 's/^RUSTC_VERSION="(.*)"/\1/p' bazel/constants.scl)
included=("CVE-2024-43093 Fix" "FUSE-BPF Leak Fix") disabled=()
cached=$(sed -nE 's/^ *Hits:.*\( *([0-9.]+%)\).*/\1/p' ccache.log 2>/dev/null | head -1)
partitions=$(awk '/: [0-9]+ modules$/ { n += $2 } END { if (n) print n " modules" }' images.log 2>/dev/null)
{
  echo "## Kernel ${KERNEL_VERSION:-7.3} · rango"
  echo
  if [ "$JOB_STATUS" != success ]; then
    echo "> [!CAUTION]"
    echo "> This build failed. $(head -1 failure 2>/dev/null)"
  fi
  if [ -n "$PACKAGE_URL" ]; then
    echo "> [!WARNING]"
    echo "> Back up all partitions before flashing."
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
  check "Compilation" "$COMPILE_RESULT" "${COMPILE_TIME:-}${cached:+ · $cached cached}"
  check "Driver interface" "$MODULES_RESULT" "$(head -1 report.md 2>/dev/null)"
  check "Driver partitions" "$PARTITIONS_RESULT" "$partitions"

  echo
  echo "### Features"
  echo
  echo "| Component | Version | Source |"
  echo "| :--- | :--- | :--- |"
  if [ "$VARIANT" != None ]; then
    component KernelSU KSU drivers/kernelsu/Makefile KSU_VERSION
  else
    disabled+=(KernelSU)
  fi
  component SUSFS KSU_SUSFS include/linux/susfs.h SUSFS_VERSION
  component NoMount NOMOUNT fs/nomount/nomount.h NOMOUNT_BASE_VERSION
  component ADIOS MQ_IOSCHED_ADIOS block/adios.c ADIOS_VERSION
  component "TCP BBRv3" TCP_CONG_BBR3 net/ipv4/tcp_bbr3.c BBR_VERSION
  feature "Re:Kernel(-X)" REKERNEL
  feature "VPNHide Next" VPNHIDE
  feature "fgetpriority" FGETPRIORITY
  feature "RKP vb_state Green" RKPVB
  feature "Droidspaces & NTSync" NTSYNC
  feature "IPSET & Enhanced NAT" IP_SET
  feature "KernelSU Debug" KSU_DEBUG
  list "Included" "${included[@]}"
  list "Not included" "${disabled[@]}"

  echo
  echo "### Build"
  echo
  echo "| Name | \`${KERNEL_VERSION:-7.3}${LOCALVERSION:-}\` |"
  echo "| :--- | :--- |"
  [ "$VARIANT" = None ] || echo "| Hook | ${XX_HOOK_MODE^} |"
  echo "| Source | [\`${GITHUB_SHA:0:12}\`]($repo/commit/$GITHUB_SHA) |"
  echo "| Compiler | Clang $clang · Rust $rust |"
  echo "| Time | ${KBUILD_BUILD_TIMESTAMP:--} |"
  echo "| Builder | ${KBUILD_BUILD_USER:-}@${KBUILD_BUILD_HOST:-} |"

  if [ "$JOB_STATUS" != success ]; then
    grep -hE 'error:|undefined symbol|\*\*\* \[' *.log > errors.log 2>/dev/null
    details "Configuration errors" failure
    details "Compiler errors" errors.log
    [ "$MODULES_RESULT" = failure ] && cat report.md
    [ "$PARTITIONS_RESULT" = failure ] && details "Partition images" images.log
  fi
  details "Config changes against gki_defconfig" config.diff
} >> "$GITHUB_STEP_SUMMARY"
