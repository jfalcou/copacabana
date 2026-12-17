#!/bin/sh
##======================================================================================================================
##  SAMPLE - @brief@
##  Copyright : SAMPLE Project Contributors
##  SPDX-License-Identifier: BSL-1.0
##======================================================================================================================
## Runs a test the rvv128 preset built.
exec qemu-riscv64 --cpu rva23u64,zfh=false,zfhmin=false,zvfh=false,zvfhmin=false,vlen=128 "$@"
