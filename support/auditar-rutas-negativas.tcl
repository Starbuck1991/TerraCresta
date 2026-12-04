# Un peor camino por destino: evita que un único grupo oculte otros fallos.
set build_project [lindex $argv 0]
set destination [lindex $argv 1]
file mkdir $destination
project_open $build_project
create_timing_netlist
read_sdc
if {[llength $argv] > 2} {source [lindex $argv 2]}
update_timing_netlist
report_timing -setup -npaths 1000 -nworst 1 -less_than_slack 0.0 -detail path_only -file $destination/destinos-setup-negativos.txt
report_timing -hold -npaths 1000 -nworst 1 -less_than_slack 0.0 -detail path_only -file $destination/destinos-hold-negativos.txt
report_timing -setup -to [get_registers {*|z80_din[*]}] -npaths 8 -nworst 1 -detail path_only -file $destination/captura-z80.txt
delete_timing_netlist
project_close
