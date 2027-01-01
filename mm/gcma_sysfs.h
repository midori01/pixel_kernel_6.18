/* SPDX-License-Identifier: GPL-2.0 */
#ifndef __GCMA_SYSFS_H__
#define __GCMA_SYSFS_H__

extern atomic64_t gcma_stats[NUM_OF_GCMA_STAT];

static inline void gcma_stat_inc(enum gcma_stat_type type)
{
	if (IS_ENABLED(CONFIG_GCMA_SYSFS))
		atomic64_inc(&gcma_stats[type]);
}

static inline void gcma_stat_dec(enum gcma_stat_type type)
{
	if (IS_ENABLED(CONFIG_GCMA_SYSFS))
		atomic64_dec(&gcma_stats[type]);
}

static inline void gcma_stat_add(enum gcma_stat_type type, unsigned long delta)
{
	if (IS_ENABLED(CONFIG_GCMA_SYSFS))
		atomic64_add(delta, &gcma_stats[type]);
}

static inline void gcma_stat_sub(enum gcma_stat_type type, unsigned long delta)
{
	if (IS_ENABLED(CONFIG_GCMA_SYSFS))
		atomic64_sub(delta, &gcma_stats[type]);
}

#endif
