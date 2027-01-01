execute at @s run tp @s 50.5 51.0 7.5 ~ ~
scoreboard players set @s vc_cd 40
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Transporting to USS Enterprise - Deck 13",color:"aqua"}
execute if entity @s[type=minecraft:player] run playsound minecraft:entity.enderman.teleport player @s ~ ~ ~ 1 1
