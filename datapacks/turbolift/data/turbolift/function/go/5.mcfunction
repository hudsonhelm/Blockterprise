function turbolift:open/5
execute at @s run tp @s 16.5 19.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 5
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 18 - Trunk",color:"aqua"}
