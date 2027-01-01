/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef __ARM_SMMU_V3_MODULE__
#define __ARM_SMMU_V3_MODULE__

#if defined(__KVM_NVHE_HYPERVISOR__) && defined(MODULE)

#include <asm/kvm_pkvm_module.h>
#include <nvhe/trace/trace.h>

extern const struct pkvm_module_ops		*mod_ops;

#define CALL_FROM_OPS(fn, ...)			mod_ops->fn(__VA_ARGS__)

#undef memset
#undef memcpy
#undef kvm_flush_dcache_to_poc
#undef hyp_smp_processor_id

/* Needs alternatives which is not supported at the moment. */
#undef cmpxchg64_relaxed
#define cmpxchg64_relaxed			__ll_sc__cmpxchg_case_64

#define hyp_free(x)				CALL_FROM_OPS(hyp_free, x)
#define hyp_alloc(x)				CALL_FROM_OPS(hyp_alloc, x)
#define pkvm_iommu_alloc_pages(x)		CALL_FROM_OPS(iommu_alloc_pages, x)
#define pkvm_iommu_free_pages(x)		CALL_FROM_OPS(iommu_free_pages, x)
#define kvm_flush_dcache_to_poc(x, y)		CALL_FROM_OPS(flush_dcache_to_poc, x, y)
#define ___pkvm_host_donate_hyp_prot(x, y, z, w) CALL_FROM_OPS(host_donate_hyp_prot, x, y, z, w)
#define __pkvm_host_donate_hyp_mmio(x, y, z)	CALL_FROM_OPS(host_donate_hyp_mmio, x, y, z)
#define __pkvm_host_donate_hyp(x, y)		CALL_FROM_OPS(host_donate_hyp, x, y)
#define __pkvm_hyp_donate_host(x, y)		CALL_FROM_OPS(hyp_donate_host, x, y)
#define __pkvm_host_share_hyp(x, y)		CALL_FROM_OPS(host_share_hyp, x, y)
#define hyp_pin_shared_mem(x, y)		CALL_FROM_OPS(pin_shared_mem, x, y)
#define pkvm_iommu_iotlb_gather_add_page(x, y, z, w) \
						CALL_FROM_OPS(iommu_iotlb_gather_add_page, x, y, z, w)
#define pkvm_iommu_unuse_dma(x, y)		CALL_FROM_OPS(host_unuse_dma, x, y)
#define pkvm_iommu_alloc_pages_atomic(x)	CALL_FROM_OPS(iommu_alloc_pages_atomic, x)
#define pkvm_iommu_free_pages_atomic(x)		CALL_FROM_OPS(iommu_free_pages_atomic, x)
#define hyp_smp_processor_id()			CALL_FROM_OPS(hyp_smp_processor_id)
#define pkvm_iommu_request_hyp_alloc()		CALL_FROM_OPS(request_hyp_alloc)
#define pkvm_init_hvc_pd(x, y) CALL_FROM_OPS(init_hvc_pd, x, y)
#define pkvm_iommu_use_dma(x, y) CALL_FROM_OPS(host_use_dma, x, y)
#define __pkvm_host_unshare_hyp(x, y) CALL_FROM_OPS(host_unshare_hyp, x, y)
#define hyp_unpin_shared_mem(x, y) CALL_FROM_OPS(unpin_shared_mem, x, y)
#else
static inline void trace_hyp_printk(const char *fmt, ...)
{
}
#endif

#ifdef MODULE
int smmu_init_hyp_module(const struct pkvm_module_ops *ops);
#endif

#endif /* __ARM_SMMU_V3_MODULE__ */
