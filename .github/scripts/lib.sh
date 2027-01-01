# SPDX-License-Identifier: GPL-2.0-only

fail() {
  echo "::error::$*"
  echo "$*" > failure
  exit 1
}
