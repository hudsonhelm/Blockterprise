function turbolift:open/12
execute at @s run tp @s 16.5 47.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 12
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 46 - Trunk",color:"aqua"}
