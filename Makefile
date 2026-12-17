CLANG ?= clang
SAW ?= saw

CFLAGS := -std=c11 -O0 -emit-llvm -c

.PHONY: all prove clean

all: simon32_64.bc

simon32_64.bc: simon32_64.c
	$(CLANG) $(CFLAGS) $< -o $@

prove: simon32_64.bc
	$(SAW) top_level_proof.saw

clean:
	rm -f simon32_64.bc
