setblock 80 59 -1 minecraft:air
setblock 80 60 -1 minecraft:air
execute positioned 80.5 59.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 80 59 0 minecraft:air
setblock 80 60 0 minecraft:air
execute positioned 80.5 59.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_18 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_18] run function turbolift:indicator/18
