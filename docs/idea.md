# Shadowbricks: idea brief

## Problem

Shadow-art generators can create a volume whose orthographic shadows match multiple
silhouettes, while brick-conversion tools can turn an existing volume into a brick model.
Makers still have to bridge those workflows by hand, then discover late that the result
cannot be assembled from their brick inventory or checked against the source silhouettes.

## Product

Shadowbricks is a local-first command-line tool that takes two row-compatible black-and-white
silhouettes (front and side) and produces a physical-build plan made from common interlocking
bricks:

- an LDraw model with one `STEP` per layer;
- a bill of materials;
- layer-by-layer HTML build maps;
- a machine-readable manifest; and
- a verifier that reconstructs both projections and checks coverage, inventory, overlap, and
  layer support.

The first release deliberately solves one small, visually demonstrable problem well. It does
not include a web app, accounts, AI image generation, arbitrary light directions, or structural
physics simulation.

## Audience

- brick hobbyists who want an unusual desk sculpture;
- makers and educators teaching projections, voxels, and constraint solving;
- LDraw users who want a deterministic starting model rather than manual voxel placement.

## Differentiation evidence

Research on 2026-08-21 found adjacent projects, but no exact repository-name or workflow match:

- [Multidirectional-Light-Sculptures](https://github.com/BU-Coursework/Multidirectional-Light-Sculptures)
  optimizes a general shadow sculpture, but does not produce a constrained brick inventory,
  LDraw build steps, BOM, and projection acceptance report.
- [legolization](https://github.com/hbmartin/legolization) converts an existing mesh to bricks,
  but does not synthesize the source volume from two silhouettes or self-verify those shadows.
- The exact-name search for
  [`shadowbricks`](https://github.com/search?q=shadowbricks&type=repositories) returned no
  repository at research time.

This is a bounded search result, not a claim that no similar work can exist anywhere.

## Why it can attract attention

The repository has a five-minute path from two tiny images to a renderable model and printable
instructions. The input/output transformation is easy to understand in a short animation or
README image, the result can become a physical object, and every demo is reproducible without a
GPU, cloud account, or proprietary service. Stars are never guaranteed; discoverability depends
on presentation and later community work as much as code.

## Scope and risk

- **Complexity:** medium. Projection synthesis is exact; brick planning is a bounded search.
- **Primary technical risk:** finite inventory can make exact covering expensive. v0.1 caps the
  search and fails visibly with repair guidance instead of hanging.
- **Physical claim boundary:** “buildable” means exact cell coverage with catalogued pieces and
  at least one stud of support below every non-base brick. It is not a load-bearing, clutch-power,
  or drop-test certification.
- **Trademark boundary:** LEGO® is a trademark of the LEGO Group, which does not sponsor,
  authorize, or endorse this project. LDraw™ is a community CAD format. Shadowbricks is
  unofficial and uses generic wording except when compatibility must be clear.
