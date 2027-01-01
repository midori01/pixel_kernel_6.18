/* SPDX-License-Identifier: GPL-2.0 */
/*
 * Copyright 2024 Google LLC
 */
#ifndef __ANDROID_ACCESSORY_H
#define __ANDROID_ACCESSORY_H

#include <linux/usb/composite.h>
#include <linux/usb/ch9.h>

bool android_acc_req_match_composite(struct usb_composite_dev *cdev,
		const struct usb_ctrlrequest *ctrl);
int android_acc_setup_composite(struct usb_composite_dev *cdev,
		const struct usb_ctrlrequest *ctrl);
void android_acc_disconnect(void);
void android_acc_reset(void);

#endif /* __ANDROID_ACCESSORY_H */
