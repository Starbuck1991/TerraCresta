# sys/sys_top.sdc ya declara los relojes de entrada y los PLL.
# Estos pulsos se usan también como relojes de RAM y CPU, no solo como enables.
# Cada pulso permanece alto un ciclo de clk_sys (96 MHz). Los periodos salen
# de los contadores de terracresta.sv: 16, 12, 6 y 24 ciclos, respectivamente.
set tc_clock_source [get_pins -compatibility_mode {emu|pll|*|divclk}]
if {[get_collection_size $tc_clock_source] != 1} {
    error "Terra Cresta: no se identifica un único reloj principal"
}
foreach {tc_signal tc_edges} {
    clk_6M  {1 3 33}
    clk_8M  {1 3 25}
    clk_16M {1 3 13}
    clk_4M  {1 3 49}
} {
    set tc_target [get_registers *|$tc_signal]
    if {[get_collection_size $tc_target] != 1} {
        error "Terra Cresta: no se identifica el registro $tc_signal"
    }
    create_generated_clock -name tc_$tc_signal -source $tc_clock_source -edges $tc_edges $tc_target
}

# Mantener los relojes derivados junto al PLL del núcleo y conservar la
# separación respecto a los dominios externos que establece sys_top.sdc.
set_clock_groups -exclusive \
    -group [get_clocks {*emu*divclk tc_clk_*}] \
    -group [get_clocks {pll_hdmi|*|divclk pll_audio|*|divclk spi_sck hdmi_sck *|h2f_user0_clk FPGA_CLK1_50 FPGA_CLK2_50 FPGA_CLK3_50}]
derive_clock_uncertainty

# z80_read_sample retrasa un ciclo el enable registrado de clk_4M.
# z80_din se actualiza dos ciclos después de la subida común de los
# divisores de 4 y 8 MHz. La CPU consume el dato diez ciclos después (12-2).
# Los contadores arrancan explícitamente a cero. La ruta inversa dispone
# de dos ciclos porque se ha retrasado físicamente el registro receptor.
set tc_z80_input [get_registers {*|z80_din[*]}]
if {[get_collection_size $tc_z80_input] != 8} {
    error "Terra Cresta: no se identifican los ocho bits de z80_din"
}
set_multicycle_path -setup -start 10 -from $tc_z80_input -to [get_clocks tc_clk_8M]
# Conservar la comprobación de hold de la relación original.
set_multicycle_path -hold -start 9 -from $tc_z80_input -to [get_clocks tc_clk_8M]
set_multicycle_path -setup -end 2 -from [get_clocks tc_clk_8M] -to $tc_z80_input
set_multicycle_path -hold -end 1 -from [get_clocks tc_clk_8M] -to $tc_z80_input

# Las escrituras del Z80 usan el mismo enable diferido de dos ciclos.
# No se modifican los caminos procedentes del 68000 hacia el latch compartido.
set tc_z80_audio [get_registers {*|dac1[*] *|dac2[*] *|sound_data[*] *|sound_addr *|sound_wr *|sound_latch[*]}]
# Un bit lógico puede tener varias réplicas o registros retimados. Comprobar
# cobertura por bit, no un número físico fijo que cambia durante el ajuste.
foreach {tc_audio_name tc_audio_width} {dac1 8 dac2 8 sound_data 8 sound_addr 1 sound_wr 1 sound_latch 8} {
    for {set tc_audio_bit 0} {$tc_audio_bit < $tc_audio_width} {incr tc_audio_bit} {
        if {$tc_audio_width == 1} {
            set tc_audio_pattern [format {\|%s($|~|_)} $tc_audio_name]
        } else {
            set tc_audio_pattern [format {\|%s\[%d\]} $tc_audio_name $tc_audio_bit]
        }
        set tc_audio_found 0
        foreach_in_collection tc_audio_node $tc_z80_audio {
            if {[regexp $tc_audio_pattern [get_node_info -name $tc_audio_node]]} {
                set tc_audio_found 1
                break
            }
        }
        if {!$tc_audio_found} {
            error "Terra Cresta: falta cobertura del registro $tc_audio_name, bit $tc_audio_bit"
        }
    }
}
set_multicycle_path -setup -end 2 -from [get_clocks tc_clk_8M] -to $tc_z80_audio
set_multicycle_path -hold -end 1 -from [get_clocks tc_clk_8M] -to $tc_z80_audio

# Tras contar el segundo pulso de RAM se registra el byte en el siguiente
# ciclo, dos ciclos de clk_sys después de la subida de clk_16M. Ready se
# publica junto al byte registrado; el motor lo consume en el ciclo posterior.
set tc_hs_read_data [get_registers {*|hs_rdata[*]}]
if {[get_collection_size $tc_hs_read_data] != 8} {
    error "Terra Cresta: no se identifican los ocho bits del registro de lectura Hiscore"
}
set_multicycle_path -setup -end 2 -from [get_clocks tc_clk_16M] -to $tc_hs_read_data
set_multicycle_path -hold -end 1 -from [get_clocks tc_clk_16M] -to $tc_hs_read_data

# sys_top genera io_strobe como ~rack & io_clk y actualiza rack al aceptarlo:
# debe existir al menos un ciclo sin strobe entre dos cambios de ioctl_addr.
# hps_io registra wr y después ioctl_wr; el puerto B escribe dos ciclos
# después de recibir la dirección. Su salida de lectura no está conectada.
# Los registros de dirección intermedios sin escritura no son observables.
set tc_program_addr_source [get_registers {*hps_io*ioctl_addr*}]
set tc_program_addr_target [get_registers {*rom64kx8_L*portb_address_reg* *rom64kx8_H*portb_address_reg*}]
if {[get_collection_size $tc_program_addr_source] == 0 || [get_collection_size $tc_program_addr_target] == 0} {
    error "Terra Cresta: no se identifica el camino de dirección de programación de ROM"
}
set_multicycle_path -setup -end 2 -from $tc_program_addr_source -to $tc_program_addr_target
set_multicycle_path -hold -end 1 -from $tc_program_addr_source -to $tc_program_addr_target
