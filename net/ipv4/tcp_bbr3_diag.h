/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _TCP_BBR3_DIAG_H
#define _TCP_BBR3_DIAG_H

#include <linux/inet_diag.h>
#include "tcp_bbr3.h"

union tcp_cc_info_buffer {
	union tcp_cc_info legacy;
	struct tcp_bbr3_info bbr3;
};

size_t tcp_bbr3_diag(struct sock *sk, u32 ext, int *attr,
		     struct tcp_bbr3_info *info);
size_t tcp_get_cc_info(struct sock *sk, u32 ext, int *attr,
		       union tcp_cc_info_buffer *info);

#endif
