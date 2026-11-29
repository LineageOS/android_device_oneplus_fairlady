#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

import re

from extract_utils.fixups_blob import (
    BlobFixupCtx,
    File,
)
from extract_utils.tools import (
    llvm_objdump_path,
)
from extract_utils.utils import (
    run_cmd,
)


def blob_fixup(
    ctx: BlobFixupCtx,
    file: File,
    file_path: str,
    *args,
    **kwargs,
):
    # OemLayer::OStaticMetadataUtil::InitHiResSensorCapabilities(camera_info*)
    disassemble_symbol = '_ZN8OemLayer19OStaticMetadataUtil27InitHiResSensorCapabilitiesEP11camera_info'

    # paciasp
    from_instruction = bytes.fromhex('3f 23 03 d5')[::-1].hex()

    # ret
    to_instruction = bytes.fromhex('c0 03 5f d6')

    segments = [
        (int(vaddr, 16), int(off, 16), int(filesz, 16))
        for off, vaddr, filesz in re.findall(
            r'LOAD off\s+(0x[0-9a-f]+) vaddr (0x[0-9a-f]+).*\n'
            r'\s+filesz (0x[0-9a-f]+)',
            run_cmd([llvm_objdump_path, '-p', file_path]),
        )
    ]

    for line in run_cmd(
        [
            llvm_objdump_path,
            f'--disassemble-symbols={disassemble_symbol}',
            file_path,
        ]
    ).splitlines():
        line = line.split(maxsplit=2)

        if len(line) != 3:
            continue

        offset, instruction, _ = line

        if instruction != from_instruction:
            continue

        offset = int(offset[:-1], 16)
        offset = next(
            offset - vaddr + off
            for vaddr, off, filesz in segments
            if vaddr <= offset < vaddr + filesz
        )

        with open(file_path, 'rb+') as f:
            f.seek(offset)
            f.write(to_instruction)

        break
