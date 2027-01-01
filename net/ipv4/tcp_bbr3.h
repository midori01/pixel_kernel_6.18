/* SPDX-License-Identifier: GPL-2.0 */
#ifndef _TCP_BBR3_H
#define _TCP_BBR3_H

#include <net/tcp.h>

/* Per-ACK inputs are kept separate from the GKI rate_sample callback ABI. */
struct bbr3_ack {
	u32 prior_lost;
	u32 tx_in_flight;
	s32 lost;
	bool is_ece;
	bool is_acking_tlp_retrans_seq;
};

struct bbr3_ca {
	struct bbr3_ack ack;
	bool tlp_orig_data_app_limited;
};

static inline struct bbr3_ca *tcp_bbr3_ca(const struct sock *sk)
{
#ifdef CONFIG_TCP_CONG_BBR3
	if (rcu_access_pointer(tcp_sk(sk)->bbr3))
		return inet_csk_ca(sk);
#endif
	return NULL;
}

extern struct tcp_congestion_ops tcp_bbr3_cong_ops;
void tcp_bbr3_skb_marked_lost(struct sock *sk, const struct sk_buff *skb);
void tcp_bbr3_tlp_recovery(struct sock *sk);

#endif
