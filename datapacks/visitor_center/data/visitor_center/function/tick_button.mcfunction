execute unless score $beam vc_latch matches 1 if block 94 -18 -6 minecraft:oak_button[powered=true] run function visitor_center:beam
execute if block 94 -18 -6 minecraft:oak_button[powered=true] run scoreboard players set $beam vc_latch 1
execute if block 94 -18 -6 minecraft:oak_button[powered=false] run scoreboard players set $beam vc_latch 0
