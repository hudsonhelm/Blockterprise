function turbolift:open/6
execute at @s run tp @s 16.5 23.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 6
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 22 - Trunk",color:"aqua"}
