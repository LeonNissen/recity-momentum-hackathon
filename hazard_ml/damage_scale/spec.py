"""Frozen model identities and old checkpoints; no heavyweight imports."""

CONFIGS = {
    "resnet50-post": {"model": "resnet50.a1_in1k", "method": "post"},
    "resnet50-paired": {"model": "resnet50.a1_in1k", "method": "paired"},
    "convnext-base-paired": {"model": "convnext_base.fb_in22k_ft_in1k", "method": "paired"},
    "swin-base-paired": {"model": "swin_base_patch4_window7_224.ms_in22k_ft_in1k", "method": "paired"},
}
MODEL_PINS = {
    "resnet50.a1_in1k": {"revision": "767268603ca0cb0bfe326fa87277f19c419566ef", "license": "Apache-2.0"},
    "convnext_base.fb_in22k_ft_in1k": {"revision": "67758fcbcf9f007ec7630bf8636b74a8f24e52a0", "license": "Apache-2.0"},
    "swin_base_patch4_window7_224.ms_in22k_ft_in1k": {
        "revision": "a6a1eb2321b4f556fa0fa243fb777d47679f13c9",
        "license": "MIT",
    },
}
OLD_BASELINES = {
    "post_baseline": {
        "trial": "post-seed0",
        "sha256": "e319cc2ae864c9acd447566e0c21fb3cb71aaaaf33b52457695b868e0b3dc365",
    },
    "old_paired_baseline": {
        "trial": "paired-seed1",
        "sha256": "9509a972525bed3fab80f140169fba83be6133b3e8ccfd2ca70bfca95d65ec90",
    },
}
