function turbolift:open/16
execute at @s run tp @s 81.5 51.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 16
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 13 - Saucer",color:"aqua"}
