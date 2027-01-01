/* SPDX-License-Identifier: GPL-2.0 */
#ifndef __KVM_ARM_SMMU_V3_H
#define __KVM_ARM_SMMU_V3_H

#include <arm-smmu-v3/arm-smmu-v3-common.h>
#include <asm/kvm_asm.h>
#include <asm/kvm_host.h>
#include <kvm/power_domain.h>

/*
 * Parameters from the trusted host:
 * @mmio_addr		base address of the SMMU registers
 * @mmio_size		size of the registers resource
 *
 * Other members are filled and used at runtime by the SMMU driver.
 */
struct hyp_arm_smmu_v3_device {
	struct kvm_power_domain	power_domain;
	u32			lock; /* hyp_spinlock_t, shared layout with EL1 */
	bool			power_is_off;
	phys_addr_t		mmio_addr;
	size_t			mmio_size;
	unsigned long		features;

	void __iomem		*base;
	u32			cmdq_prod;
	u64			*cmdq_base;
	size_t			cmdq_log2size;
	/* strtab_cfg.l2.l2ptrs is not used, instead computed from L1 */
	struct arm_smmu_strtab_cfg strtab_cfg;
	size_t			oas;
	size_t			ias;
	size_t			pgsize_bitmap;
	size_t			ssid_bits;
	u32			asid_bits;
	u32			vmid_bits;
	u32			options;
};

extern size_t kvm_nvhe_sym(kvm_hyp_arm_smmu_v3_count);
#define kvm_hyp_arm_smmu_v3_count kvm_nvhe_sym(kvm_hyp_arm_smmu_v3_count)

extern struct hyp_arm_smmu_v3_device *kvm_nvhe_sym(kvm_hyp_arm_smmu_v3_smmus);
#define kvm_hyp_arm_smmu_v3_smmus kvm_nvhe_sym(kvm_hyp_arm_smmu_v3_smmus)

#define for_each_smmu(smmu) \
	for ((smmu) = kvm_hyp_arm_smmu_v3_smmus; \
	     (smmu) != &kvm_hyp_arm_smmu_v3_smmus[kvm_hyp_arm_smmu_v3_count]; \
	     (smmu)++)

/* Reserved for the driver-owned host identity page table. */
#define PIXEL_SMMU_IDMAP_ID 0
#define PIXEL_SMMU_DOMAIN_DISABLE_CONTPTE BIT(16)

enum kvm_arm_smmu_domain_type {
	KVM_ARM_SMMU_DOMAIN_BYPASS = -1,
	KVM_ARM_SMMU_DOMAIN_ANY = KVM_IOMMU_DOMAIN_ANY_TYPE,
	KVM_ARM_SMMU_DOMAIN_S1,
	KVM_ARM_SMMU_DOMAIN_S2,
	KVM_ARM_SMMU_DOMAIN_MAX,
};

extern struct pkvm_iommu_ops smmu_ops;

enum hyp_arm_smmu_v3_err_type {
	HYP_ARM_SMMU_V3_ERR_NONE,
	HYP_ARM_SMMU_V3_ERR_CMDQ_TIMEOUT, /* command queue time out */
};

struct hyp_arm_smmu_v3_err {
	pkvm_handle_t smmu_id;
	enum hyp_arm_smmu_v3_err_type type;
	union {
		struct {
			u32 cmdq_prod;
			u32 cmdq_cons;
			u64 cmdq_prod_sw;
		};
	};
} ____cacheline_aligned_in_smp;;

extern struct hyp_arm_smmu_v3_err *kvm_nvhe_sym(kvm_hyp_smmu_last_err);
#define kvm_hyp_smmu_last_err kvm_nvhe_sym(kvm_hyp_smmu_last_err)

struct hyp_arm_smmu_v3_global_config {
	phys_addr_t	block_region_start;
	size_t		block_region_size;
	bool		use_smc_s2;
	bool            s2_non_coherent_ttw;
};

extern struct hyp_arm_smmu_v3_global_config kvm_nvhe_sym(kvm_hyp_smmu_global_config);
#define kvm_hyp_smmu_global_config kvm_nvhe_sym(kvm_hyp_smmu_global_config)

#define ARM_SMMU_FORCE_CACHEABLE	BIT(0)
#define ARM_SMMU_TCU_PREFETCH_FORWARD	BIT(1)
#define ARM_SMMU_TCU_PREFETCH_BACKWARD	BIT(2)
#define ARM_SMMU_ATTACH_DEV_LAST_SID	BIT(3)
#define ARM_SMMU_DISABLE_CONTPTE	BIT(4)

#define KVM_SMMU_S1_DOMAIN_VMID		1
#define KVM_SMMU_DOMAIN_NR_START	(KVM_SMMU_S1_DOMAIN_VMID + 1)

#endif /* __KVM_ARM_SMMU_V3_H */
