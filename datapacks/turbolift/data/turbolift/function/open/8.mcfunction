setblock 18 31 -1 minecraft:air
setblock 18 32 -1 minecraft:air
execute positioned 18.5 31.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 31 0 minecraft:air
setblock 18 32 0 minecraft:air
execute positioned 18.5 31.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_8 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_8] run function turbolift:indicator/8
