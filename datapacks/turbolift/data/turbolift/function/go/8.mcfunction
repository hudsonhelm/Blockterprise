function turbolift:open/8
execute at @s run tp @s 16.5 31.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 8
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 30 - Trunk",color:"aqua"}
