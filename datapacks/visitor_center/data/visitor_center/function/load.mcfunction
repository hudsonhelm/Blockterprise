scoreboard objectives add vc_cd dummy
scoreboard objectives add vc_latch dummy
scoreboard objectives add vc_boot dummy
scoreboard objectives add vc_leave minecraft.custom:minecraft.leave_game
scoreboard objectives add vc_seen dummy
scoreboard players reset * vc_cd
scoreboard players set $boot vc_boot 5
scoreboard players set $beam vc_latch 0
forceload add 48 -32 111 47
