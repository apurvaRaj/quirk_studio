/**
 * Quirk Studio renderer (Node 22).
 *
 * M1 is only the package skeleton. The runtime (seek/probe protocol, seeded RNG,
 * step quantizer), capture and elements arrive from the M2 capture spike on;
 * see docs/decisions.md.
 */

/** Renderer identity; part of every segment cache key (handover section 9). */
export const RUNTIME_VERSION = "0.1.0";

/** Node major version the renderer is built and tested on. */
export const NODE_MAJOR = 22;
