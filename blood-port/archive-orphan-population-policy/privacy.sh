#!/usr/bin/env bash
set -euo pipefail
cd "$1";test -d mempool -a ! -e populationprobe -a ! -e workspace.original.blood
cp workspace.blood workspace.original.blood
trap 'mv workspace.original.blood workspace.blood; rm -rf populationprobe populationprobe.log' EXIT
mkdir populationprobe
cat > populationprobe/package.blood <<'PKG'
Package{name:"external_archive_population_probe",src:".",caps:[],deps:[Dep{name:"kaspa_mempool_validation"}]}
PKG
sed -i 's/members:\[/members:["populationprobe",/' workspace.blood
printf 'namespace external_archive_population_probe\npub fn positive(s:kaspa.mempool_validation.PopulationModel)->kaspa.mempool_validation.PopulationSnapshot{kaspa.mempool_validation.inspect_population(s)}\n' > populationprobe/attempt.blood
"${BLOOD:-blood}" check populationprobe
probe_one(){
 local name="$1" expected="$2" code="$3"
 printf 'namespace external_archive_population_probe\n%s\n' "$code" > populationprobe/attempt.blood
 if "${BLOOD:-blood}" check populationprobe > populationprobe.log 2>&1;then echo "UNSAFE: $name compiled";exit 1;fi
 if ! grep -Ei "$expected" populationprobe.log >/dev/null || ! grep -F 'populationprobe/attempt.blood' populationprobe.log >/dev/null;then cat populationprobe.log;exit 1;fi
 echo "$name: refused compilation"
}
probe_one sealed_scope 'sealed_field_read.*scope|sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.PopulationModel)->kaspa.mempool_validation.PopScope{s.scope}'
probe_one sealed_next 'sealed_field_read.*next|sealed_field_read' 'pub fn attempt(s:kaspa.mempool_validation.PopulationEvent)->kaspa.mempool_validation.PopulationModel{s.next.clone()}'
probe_one private_population_issuer 'unbound_name: kaspa.mempool_validation|unbound_name.*pop_make|privacy_violation.*pop_make' 'pub fn attempt(){let _=kaspa.mempool_validation.pop_make(.ArchiveComparison,[],[],[])}'
probe_one private_archive_model 'unbound_name: kaspa.mempool_validation|unbound_name.*pop_archive_model|privacy_violation.*pop_archive_model' 'pub fn attempt(s:kaspa.mempool_validation.PromotionSession){let _=kaspa.mempool_validation.pop_archive_model(s)}'
probe_one private_orphan_event 'unbound_name: kaspa.mempool_validation|unbound_name.*pop_event|privacy_violation.*pop_event' 'pub fn attempt(s:kaspa.mempool_validation.PopulationModel,p:kaspa.mempool_validation.PopProducer){let _=kaspa.mempool_validation.pop_event(s,p)}'
echo "5/5 external population private scope/issuer probes refused compilation"
