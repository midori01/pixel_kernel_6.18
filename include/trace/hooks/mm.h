/* SPDX-License-Identifier: GPL-2.0 */
#undef TRACE_SYSTEM
#define TRACE_SYSTEM mm

#define TRACE_INCLUDE_PATH trace/hooks

#if !defined(_TRACE_HOOK_MM_H) || defined(TRACE_HEADER_MULTI_READ)
#define _TRACE_HOOK_MM_H

#include <linux/mmzone.h>
#include <trace/hooks/vendor_hooks.h>

struct compact_control;

DECLARE_RESTRICTED_HOOK(android_rvh_bitmap_find_best_next_area,
		TP_PROTO(unsigned long *bitmap,
			unsigned long bitmap_maxno,
			unsigned long start,
			unsigned int bitmap_count,
			unsigned long mask,
			unsigned long offset,
			unsigned long *bitmap_no,
			bool status),
		TP_ARGS(bitmap, bitmap_maxno, start, bitmap_count, mask,
			offset, bitmap_no, status), 1);

DECLARE_RESTRICTED_HOOK(android_rvh_set_gfp_zone_flags,
			TP_PROTO(unsigned int *flags),	/* gfp_t *flags */
			TP_ARGS(flags), 1);
DECLARE_RESTRICTED_HOOK(android_rvh_set_readahead_gfp_mask,
			TP_PROTO(unsigned int *flags),	/* gfp_t *flags */
			TP_ARGS(flags), 1);

DECLARE_HOOK(android_vh_cma_alloc_retry,
	TP_PROTO(char *name, int *retry),
	TP_ARGS(name, retry));

DECLARE_HOOK(android_vh_oom_reaper_delay_bypass,
	TP_PROTO(struct task_struct *tsk, bool *bypass),
	TP_ARGS(tsk, bypass));

DECLARE_HOOK(android_vh_filemap_fault_end,
	TP_PROTO(struct file *file, pgoff_t pgoff),
	TP_ARGS(file, pgoff));

DECLARE_HOOK(android_vh_filemap_fault_start,
	TP_PROTO(struct file *file, pgoff_t pgoff),
	TP_ARGS(file, pgoff));

DECLARE_HOOK(android_vh_gcma_cc_allow_nonworkingset,
	TP_PROTO(bool *allow_nonworkingset),
	TP_ARGS(allow_nonworkingset));
DECLARE_HOOK(android_vh_gcma_cc_store_page_bypass,
	TP_PROTO(bool *bypass),
	TP_ARGS(bypass));

DECLARE_HOOK(android_vh_get_page_wmark,
	TP_PROTO(unsigned int alloc_flags, unsigned long *page_wmark),
	TP_ARGS(alloc_flags, page_wmark));

DECLARE_HOOK(android_vh_page_add_new_anon_rmap,
	TP_PROTO(struct page *page, struct vm_area_struct *vma,
		unsigned long address),
	TP_ARGS(page, vma, address));

DECLARE_HOOK(android_vh_page_cache_ra_order_bypass,
	TP_PROTO(struct readahead_control *ractl, struct file_ra_state *ra,
		 int new_order, gfp_t *gfp, bool *bypass),
	TP_ARGS(ractl, ra, new_order, gfp, bypass));

DECLARE_HOOK(android_vh_page_cache_readahead_end,
	TP_PROTO(struct file *file, pgoff_t pgoff),
	TP_ARGS(file, pgoff));

DECLARE_HOOK(android_vh_page_cache_readahead_start,
	TP_PROTO(struct file *file, pgoff_t pgoff,
		unsigned int size, bool sync),
	TP_ARGS(file, pgoff, size, sync));

DECLARE_HOOK(android_vh_tune_mmap_readaround,
	TP_PROTO(unsigned int ra_pages, pgoff_t pgoff,
		pgoff_t *start, unsigned int *size, unsigned int *async_size),
	TP_ARGS(ra_pages, pgoff, start, size, async_size));

DECLARE_HOOK(android_vh_watermark_fast_ok,
	TP_PROTO(unsigned int order, gfp_t gfp_mask, bool *is_watermark_ok),
	TP_ARGS(order, gfp_mask, is_watermark_ok));

DECLARE_HOOK(android_vh_workingset_memcg_refault_skip_account,
	TP_PROTO(struct folio *folio, struct lruvec *lruvec, bool *skip),
	TP_ARGS(folio, lruvec, skip));
struct mem_cgroup;
DECLARE_HOOK(android_vh_mem_cgroup_alloc,
	TP_PROTO(struct mem_cgroup *memcg),
	TP_ARGS(memcg));
DECLARE_HOOK(android_vh_mem_cgroup_free,
	TP_PROTO(struct mem_cgroup *memcg),
	TP_ARGS(memcg));
DECLARE_HOOK(android_vh_mem_cgroup_id_remove,
	TP_PROTO(struct mem_cgroup *memcg),
	TP_ARGS(memcg));
struct cgroup_subsys_state;
DECLARE_HOOK(android_vh_mem_cgroup_css_online,
	TP_PROTO(struct cgroup_subsys_state *css, struct mem_cgroup *memcg),
	TP_ARGS(css, memcg));
DECLARE_HOOK(android_vh_mem_cgroup_css_offline,
	TP_PROTO(struct cgroup_subsys_state *css, struct mem_cgroup *memcg),
	TP_ARGS(css, memcg));

DECLARE_HOOK(android_vh_process_madvise_begin,
	TP_PROTO(struct task_struct *task, int behavior),
	TP_ARGS(task, behavior));
DECLARE_HOOK(android_vh_process_madvise_iter,
	TP_PROTO(struct mm_struct *mm, int behavior, ssize_t *ret),
	TP_ARGS(mm, behavior, ret));
DECLARE_HOOK(android_vh_madvise_swapin_walk_pmd_entry,
	TP_PROTO(swp_entry_t entry),
	TP_ARGS(entry));
DECLARE_HOOK(android_vh_process_madvise,
	TP_PROTO(int behavior, ssize_t *ret, void *priv),
	TP_ARGS(behavior, ret, priv));
DECLARE_RESTRICTED_HOOK(android_rvh_ctl_dirty_rate,
	TP_PROTO(struct inode *inode),
	TP_ARGS(inode), 1);
struct kmem_cache;
DECLARE_HOOK(android_vh_slab_alloc_node,
	TP_PROTO(void *object, unsigned long addr, struct kmem_cache *s),
	TP_ARGS(object, addr, s));
DECLARE_HOOK(android_vh_slab_free,
	TP_PROTO(unsigned long addr, struct kmem_cache *s),
	TP_ARGS(addr, s));

DECLARE_RESTRICTED_HOOK(android_rvh_try_alloc_pages_gfp,
			TP_PROTO(struct page **page, unsigned int order,
				gfp_t gfp, enum zone_type highest_zoneidx),
			TP_ARGS(page, order, gfp, highest_zoneidx), 1);
DECLARE_HOOK(android_vh_adjust_kvmalloc_flags,
	TP_PROTO(unsigned int order, gfp_t *alloc_flags),
	TP_ARGS(order, alloc_flags));
DECLARE_HOOK(android_vh_mm_compaction_begin,
	TP_PROTO(struct compact_control *cc, long *vendor_ret),
	TP_ARGS(cc, vendor_ret));
DECLARE_HOOK(android_vh_mm_compaction_end,
	TP_PROTO(struct compact_control *cc, long vendor_ret),
	TP_ARGS(cc, vendor_ret));
DECLARE_HOOK(android_vh_rmqueue,
	TP_PROTO(struct zone *preferred_zone, struct zone *zone,
		unsigned int order, gfp_t gfp_flags,
		unsigned int alloc_flags, int migratetype),
	TP_ARGS(preferred_zone, zone, order,
		gfp_flags, alloc_flags, migratetype));
DECLARE_HOOK(android_vh_free_one_page_flag_check,
	TP_PROTO(unsigned long *flags),
	TP_ARGS(flags));
DECLARE_HOOK(android_vh_calc_alloc_flags,
	TP_PROTO(gfp_t gfp_mask, unsigned int *alloc_flags,
		bool *bypass),
	TP_ARGS(gfp_mask, alloc_flags, bypass));
DECLARE_HOOK(android_vh_calculate_totalreserve_pages,
	TP_PROTO(bool *skip),
	TP_ARGS(skip));

DECLARE_RESTRICTED_HOOK(android_rvh_mapping_shrinkable,
			TP_PROTO(bool *shrinkable),
			TP_ARGS(shrinkable), 1);
DECLARE_RESTRICTED_HOOK(android_rvh_do_read_fault,
	TP_PROTO(struct vm_fault *vmf, unsigned long *fault_around_pages),
	TP_ARGS(vmf, fault_around_pages), 1);
DECLARE_HOOK(android_vh_filemap_get_folio,
	TP_PROTO(struct address_space *mapping, pgoff_t index,
		int fgp_flags, gfp_t gfp_mask, struct folio *folio),
	TP_ARGS(mapping, index, fgp_flags, gfp_mask, folio));
DECLARE_HOOK(android_vh_do_async_mmap_readahead,
	TP_PROTO(struct vm_fault *vmf, struct folio *folio, bool *skip),
	TP_ARGS(vmf, folio, skip));
DECLARE_HOOK(android_vh_ra_alloc_retry,
	TP_PROTO(unsigned int *order, bool *retry),
	TP_ARGS(order, retry));
DECLARE_HOOK(android_vh_do_sync_mmap_readahead,
	TP_PROTO(struct vm_fault *vmf, bool *skip),
	TP_ARGS(vmf, skip));

DECLARE_HOOK(android_vh_mm_customize_longterm_pinnable,
	TP_PROTO(struct folio *folio, bool *is_longterm_pinnable),
	TP_ARGS(folio, is_longterm_pinnable));
DECLARE_RESTRICTED_HOOK(android_rvh_gup_longterm_locked,
	TP_PROTO(long rc, long nr_pinned_pages,
		unsigned long start, unsigned long nr_pages,
		struct page **pages),
	TP_ARGS(rc, nr_pinned_pages, start, nr_pages, pages), 5);

DECLARE_RESTRICTED_HOOK(android_rvh_madvise_pageout_begin,
			TP_PROTO(void **private),
			TP_ARGS(private), 1);
DECLARE_RESTRICTED_HOOK(android_rvh_madvise_pageout_end,
			TP_PROTO(void *private, struct list_head *folio_list),
			TP_ARGS(private, folio_list), 1);
DECLARE_RESTRICTED_HOOK(android_rvh_reclaim_folio_list,
			TP_PROTO(struct list_head *folio_list, void *private),
			TP_ARGS(folio_list, private), 1);

struct block_device;
DECLARE_RESTRICTED_HOOK(android_rvh_swap_read_folio_bdev_sync,
	TP_PROTO(struct block_device *bdev, sector_t sector,
		struct page *page, bool *read),
	TP_ARGS(bdev, sector, page, read), 4);
DECLARE_HOOK(android_vh_swap_writepage,
	TP_PROTO(unsigned long *sis_flags, struct page *page),
	TP_ARGS(sis_flags, page));

struct seq_file;
DECLARE_RESTRICTED_HOOK(android_rvh_meminfo_proc_show,
	TP_PROTO(struct seq_file *m),
	TP_ARGS(m), 1);
DECLARE_HOOK(android_vh_smaps_pte_entry,
	TP_PROTO(swp_entry_t entry, int mapcount,
		unsigned long *swap_shared, unsigned long *writeback,
		unsigned long *same, unsigned long *huge),
	TP_ARGS(entry, mapcount, swap_shared, writeback, same, huge));
DECLARE_HOOK(android_vh_show_smap,
	TP_PROTO(struct seq_file *m,
		unsigned long swap_shared, unsigned long writeback,
		unsigned long same, unsigned long huge),
	TP_ARGS(m, swap_shared, writeback, same, huge));
#endif /* _TRACE_HOOK_MM_H */
/* This part must be outside protection */
#include <trace/define_trace.h>
