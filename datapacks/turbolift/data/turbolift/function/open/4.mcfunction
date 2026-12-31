setblock 18 15 -1 minecraft:air
setblock 18 16 -1 minecraft:air
execute positioned 18.5 15.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 15 0 minecraft:air
setblock 18 16 0 minecraft:air
execute positioned 18.5 15.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_4 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_4] run function turbolift:indicator/4
