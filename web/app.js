/**
 * SMASHKARTS LIVE RACING RADAR & LEADERBOARD
 * High-performance 60 FPS Real-Time Telemetry & Tunnel Monitor
 */

// Track Geometry loaded from track/track_geometry.json
const TRACK_DATA = {
  road_path: "M 210,174 L 202,480 L 386,587 L 402,618 L 227,711 L 194,747 L 180,851 L 450,855 L 820,650 L 905,532 L 973,650 L 1149,731 L 1027,733 L 928,677 L 856,672 L 814,706 L 810,761 L 905,848 L 1495,844 L 1545,624 L 1420,572 L 1319,581 L 1511,501 L 1515,477 L 1401,418 L 1296,424 L 1232,450 L 1165,547 L 1119,570 L 1072,537 L 1051,469 L 1062,418 L 1141,332 L 1271,366 L 1500,339 L 1539,301 L 1547,233 L 1496,176 L 929,181 L 845,403 L 775,309 L 606,210 L 448,159 Z M 1459,237 L 1465,276 L 1402,311 L 1227,305 L 1175,278 L 1096,298 L 998,395 L 978,476 L 1016,568 L 1047,599 L 1112,629 L 1194,604 L 1297,481 L 1343,470 L 1408,482 L 1294,531 L 1250,593 L 1280,629 L 1402,626 L 1462,648 L 1434,704 L 1423,807 L 1431,825 L 1381,838 L 1331,825 L 1028,819 L 884,794 L 879,738 L 890,732 L 1026,781 L 1158,776 L 1209,757 L 1221,737 L 1200,688 L 1059,641 L 1007,611 L 953,489 L 928,462 L 896,453 L 990,234 L 1317,225 Z M 894,518 L 860,510 L 819,512 L 753,633 L 634,675 L 625,687 L 599,694 L 514,740 L 453,785 L 361,827 L 304,827 L 290,802 L 294,773 L 313,747 L 418,680 L 518,633 L 536,604 L 530,590 L 410,518 L 377,490 L 303,455 L 309,433 L 303,215 L 405,213 L 468,221 L 530,241 L 651,303 L 695,348 L 716,384 L 740,395 L 792,460 L 847,465 L 843,487 L 878,497 Z",
  centerline_path: "M 1368.0,840.0 L 1360.0,840.0 L 1352.0,840.0 L 1344.0,840.0 L 1336.0,840.0 L 1328.0,840.0 L 1320.0,840.0 L 1312.0,840.0 L 1304.0,840.0 L 1296.0,840.0 L 1288.0,840.0 L 1280.0,840.0 L 1272.0,840.0 L 1264.0,840.0 L 1256.0,840.0 L 1248.0,840.0 L 1240.0,840.0 L 1232.0,840.0 L 1224.0,840.0 L 1216.2,839.8 L 1208.7,839.3 L 1201.1,839.1 L 1193.5,839.5 L 1185.9,839.9 L 1178.4,839.6 L 1170.8,839.2 L 1163.2,839.2 L 1155.8,839.8 L 1148.2,839.8 L 1140.5,839.5 L 1132.9,839.1 L 1125.0,839.0 L 1117.0,839.0 L 1109.1,839.1 L 1101.5,839.5 L 1093.9,839.9 L 1086.0,840.0 L 1078.0,840.0 L 1070.2,839.8 L 1062.8,839.2 L 1055.0,839.0 L 1047.0,839.0 L 1039.0,839.0 L 1031.3,838.7 L 1023.6,838.4 L 1016.0,838.0 L 1008.4,838.4 L 1000.9,838.9 L 993.3,838.3 L 985.7,837.6 L 978.1,836.6 L 970.6,835.1 L 963.0,834.0 L 955.0,834.0 L 947.2,833.4 L 939.6,831.7 L 932.0,830.0 L 924.5,827.3 L 917.1,824.8 L 909.6,822.8 L 902.2,820.5 L 895.7,816.5 L 889.2,812.5 L 882.5,808.5 L 875.9,804.3 L 870.2,799.3 L 866.8,792.7 L 863.6,785.8 L 860.4,778.9 L 857.8,771.4 L 855.3,763.8 L 853.6,756.2 L 852.7,748.7 L 852.8,741.3 L 856.0,734.3 L 858.7,727.2 L 860.5,719.8 L 866.0,715.5 L 872.6,712.0 L 879.1,708.0 L 885.9,705.1 L 893.5,705.5 L 901.1,705.9 L 908.0,709.5 L 914.9,713.4 L 922.2,716.7 L 929.5,720.0 L 936.7,723.0 L 944.0,725.7 L 951.2,728.3 L 958.6,730.1 L 966.1,731.6 L 973.0,735.0 L 979.7,739.0 L 986.8,742.0 L 994.4,744.0 L 1002.0,746.0 L 1009.6,748.4 L 1017.2,750.8 L 1024.7,752.5 L 1032.2,753.6 L 1039.5,755.6 L 1046.8,758.1 L 1054.1,760.7 L 1061.7,760.7 L 1069.3,760.3 L 1077.0,760.0 L 1084.5,760.9 L 1092.1,761.9 L 1099.6,761.6 L 1107.1,761.1 L 1114.6,760.1 L 1122.1,759.1 L 1129.6,758.1 L 1137.1,757.1 L 1144.5,755.0 L 1151.8,752.4 L 1158.2,747.6 L 1162.9,741.6 L 1164.0,734.0 L 1164.0,726.0 L 1161.5,719.2 L 1155.6,715.3 L 1148.3,712.6 L 1140.9,709.7 L 1133.8,706.4 L 1126.8,702.9 L 1119.7,699.7 L 1112.6,696.6 L 1105.4,693.7 L 1098.3,691.0 L 1091.4,687.9 L 1085.0,683.5 L 1078.6,679.1 L 1071.7,675.7 L 1064.6,672.6 L 1057.4,669.7 L 1050.3,667.2 L 1043.1,664.6 L 1036.1,661.1 L 1029.1,657.5 L 1022.2,653.8 L 1015.5,649.8 L 1009.5,644.8 L 1003.8,639.6 L 998.8,634.1 L 993.2,628.9 L 987.0,624.0 L 981.5,619.1 L 976.4,613.6 L 972.1,607.2 L 968.2,600.7 L 964.4,594.2 L 959.6,587.8 L 955.2,581.3 L 950.3,575.1 L 945.0,569.2 L 939.9,563.2 L 934.9,557.2 L 933.0,550.0 L 932.6,542.1 L 929.6,535.1 L 926.6,528.1 L 923.7,520.8 L 921.5,513.5 L 919.1,506.4 L 915.5,499.8 L 911.3,493.4 L 907.0,487.0 L 901.0,483.0 L 894.3,479.0 L 887.7,475.3 L 881.0,472.0 L 874.1,468.8 L 867.2,465.5 L 860.7,461.5 L 854.2,457.5 L 848.1,453.2 L 841.8,448.9 L 835.4,444.6 L 830.4,438.9 L 826.1,432.3 L 820.8,426.8 L 814.2,422.2 L 807.9,417.6 L 801.8,412.9 L 796.0,407.8 L 790.7,401.9 L 785.3,396.3 L 780.0,391.0 L 774.7,385.7 L 769.5,380.2 L 765.5,373.8 L 760.2,368.7 L 754.7,363.7 L 749.3,358.3 L 744.3,352.4 L 739.4,346.2 L 734.5,340.1 L 729.5,333.9 L 724.6,327.8 L 718.6,322.9 L 712.5,318.2 L 706.3,313.6 L 700.0,309.0 L 694.4,303.8 L 688.7,298.6 L 683.5,293.1 L 678.3,287.4 L 671.5,283.7 L 664.3,280.4 L 658.7,275.6 L 652.4,270.8 L 646.1,266.5 L 639.8,262.5 L 632.9,259.2 L 626.0,256.0 L 618.5,253.5 L 611.0,251.0 L 603.8,247.8 L 597.0,244.5 L 590.3,241.2 L 583.5,238.2 L 576.2,235.6 L 568.6,233.3 L 561.0,231.0 L 553.7,228.3 L 546.2,225.8 L 538.7,223.5 L 531.2,221.5 L 523.9,220.2 L 516.5,217.3 L 509.3,214.1 L 502.5,210.4 L 495.6,206.8 L 488.6,203.3 L 481.4,200.2 L 473.9,197.4 L 466.5,195.1 L 459.0,193.0 L 451.9,190.3 L 444.4,188.7 L 436.9,187.2 L 429.0,187.0 L 421.4,186.6 L 414.1,186.1 L 406.5,186.5 L 398.9,186.9 L 391.4,186.6 L 384.0,186.0 L 376.5,185.5 L 369.0,185.0 L 361.0,185.0 L 353.0,185.0 L 345.0,185.0 L 337.1,184.7 L 329.7,183.7 L 322.0,183.0 L 314.0,183.0 L 306.6,184.9 L 299.3,186.9 L 291.9,188.6 L 284.8,191.8 L 277.9,195.5 L 271.2,199.5 L 265.5,204.4 L 261.7,210.9 L 259.3,218.1 L 257.5,225.5 L 255.9,232.9 L 254.8,240.4 L 254.0,248.0 L 254.0,256.0 L 254.5,263.5 L 255.0,271.0 L 255.0,279.0 L 255.4,286.6 L 256.2,293.9 L 257.4,301.3 L 257.7,308.7 L 257.1,316.1 L 257.4,323.6 L 257.9,331.1 L 258.0,339.0 L 257.9,346.9 L 256.7,354.4 L 256.2,361.8 L 256.8,369.2 L 257.0,377.0 L 257.0,385.0 L 257.6,392.4 L 258.2,399.8 L 258.8,407.2 L 259.0,415.0 L 259.0,423.0 L 259.0,431.0 L 259.0,439.0 L 259.0,447.0 L 259.0,455.0 L 261.0,462.3 L 265.5,467.6 L 272.4,470.8 L 278.9,474.5 L 285.2,478.5 L 291.5,482.5 L 297.7,486.7 L 303.6,492.0 L 309.7,496.8 L 316.7,500.0 L 323.5,503.5 L 330.2,507.5 L 336.7,511.7 L 342.6,517.0 L 348.6,522.1 L 354.8,526.6 L 361.0,531.0 L 367.2,535.4 L 373.4,539.9 L 380.4,543.2 L 387.5,546.2 L 394.2,549.9 L 400.2,554.9 L 406.4,559.7 L 412.9,564.2 L 419.2,568.9 L 425.1,573.9 L 431.0,579.0 L 434.7,585.8 L 438.3,592.6 L 441.7,599.4 L 444.2,606.6 L 446.0,614.0 L 441.2,620.4 L 436.8,626.6 L 432.4,632.8 L 427.3,638.7 L 422.0,644.0 L 415.7,648.3 L 408.7,652.1 L 402.2,656.0 L 395.9,660.0 L 389.6,664.0 L 382.8,667.4 L 375.9,670.6 L 368.8,674.3 L 361.8,678.1 L 355.3,682.7 L 349.1,687.6 L 342.9,692.0 L 336.6,696.0 L 329.7,699.7 L 322.6,703.2 L 315.8,707.3 L 309.3,711.9 L 302.8,716.4 L 296.5,720.8 L 290.1,725.1 L 283.8,729.5 L 278.7,735.4 L 273.9,741.6 L 269.4,747.8 L 265.0,754.0 L 261.4,760.5 L 257.8,767.4 L 254.2,774.6 L 250.8,781.6 L 247.6,788.5 L 244.5,795.7 L 241.4,803.1 L 241.0,811.0 L 241.2,818.9 L 243.0,826.0 L 246.2,832.9 L 249.9,839.1 L 257.2,839.8 L 264.8,839.3 L 272.4,838.3 L 280.1,837.4 L 287.7,837.8 L 295.3,839.2 L 303.0,840.0 L 311.0,840.0 L 319.0,840.0 L 327.0,840.0 L 335.0,840.0 L 343.0,840.0 L 350.7,839.7 L 358.4,839.4 L 366.0,839.0 L 373.5,838.5 L 381.0,838.0 L 389.0,838.0 L 397.0,838.0 L 404.6,836.1 L 412.1,833.6 L 419.4,830.9 L 426.6,828.1 L 433.8,825.2 L 440.9,822.1 L 448.0,819.0 L 454.9,815.6 L 461.7,812.1 L 468.6,808.8 L 475.7,805.5 L 482.8,802.1 L 489.8,798.3 L 496.8,794.5 L 503.6,790.7 L 510.3,786.9 L 516.9,782.6 L 523.4,778.1 L 530.2,774.4 L 537.2,770.9 L 544.2,767.2 L 551.1,763.5 L 558.0,759.5 L 564.8,755.4 L 570.9,750.7 L 577.0,746.0 L 584.1,742.2 L 591.1,738.5 L 597.7,734.5 L 604.2,730.5 L 610.5,725.9 L 616.8,721.3 L 623.7,717.7 L 631.0,715.0 L 638.3,712.3 L 645.6,709.7 L 652.9,707.2 L 660.2,704.6 L 666.7,700.7 L 672.9,696.2 L 679.5,692.4 L 686.6,689.1 L 693.8,686.0 L 701.3,683.3 L 708.4,680.1 L 715.1,676.3 L 721.9,672.7 L 729.0,670.0 L 736.1,667.3 L 742.5,663.3 L 748.8,659.1 L 755.3,655.0 L 761.8,651.0 L 768.4,647.0 L 774.9,642.8 L 781.5,638.6 L 787.9,634.2 L 794.2,629.7 L 800.4,625.1 L 805.5,619.3 L 810.1,612.9 L 814.5,606.4 L 818.5,599.6 L 823.1,593.5 L 828.0,588.0 L 830.8,580.9 L 833.6,573.9 L 835.0,566.5 L 836.6,559.2 L 841.3,553.1 L 846.0,547.0 L 847.5,539.5 L 849.0,532.0 L 851.8,524.9 L 854.6,517.9 L 857.4,510.7 L 860.2,503.4 L 862.9,496.2 L 865.7,488.9 L 868.3,481.6 L 870.8,474.2 L 873.1,466.6 L 875.4,459.1 L 878.5,452.0 L 881.6,444.9 L 883.2,437.4 L 884.5,429.8 L 886.8,422.5 L 889.5,415.3 L 892.0,408.0 L 892.0,400.0 L 892.0,392.0 L 892.3,384.1 L 894.8,376.9 L 897.4,369.8 L 899.1,362.2 L 900.6,354.5 L 902.1,346.8 L 904.6,339.5 L 908.8,332.9 L 912.8,326.2 L 915.8,319.2 L 918.9,312.2 L 922.4,305.2 L 925.8,298.2 L 929.2,291.2 L 932.5,284.2 L 935.4,277.2 L 937.0,270.0 L 937.0,262.0 L 937.2,254.1 L 938.6,246.5 L 940.0,239.0 L 944.6,232.7 L 949.4,226.6 L 954.9,221.1 L 960.5,215.5 L 966.2,209.8 L 972.7,206.5 L 980.2,205.4 L 987.7,205.6 L 995.3,206.4 L 1002.8,206.8 L 1010.4,206.4 L 1018.0,206.0 L 1026.0,206.0 L 1034.0,206.0 L 1041.5,205.5 L 1049.0,205.0 L 1057.0,205.0 L 1065.0,205.0 L 1073.0,205.0 L 1081.0,205.0 L 1089.0,205.0 L 1096.6,204.1 L 1104.1,203.1 L 1112.0,203.0 L 1119.9,203.1 L 1127.6,204.4 L 1135.2,205.6 L 1142.6,205.6 L 1150.1,205.1 L 1157.6,204.6 L 1165.1,204.1 L 1172.7,204.3 L 1180.3,204.7 L 1188.0,205.0 L 1196.0,205.0 L 1204.0,205.0 L 1212.0,205.0 L 1219.7,204.7 L 1227.2,204.2 L 1235.0,204.0 L 1243.0,204.0 L 1250.7,203.7 L 1258.1,203.1 L 1265.6,202.1 L 1273.0,201.0 L 1280.5,202.0 L 1288.0,203.0 L 1295.5,204.0 L 1303.0,205.0 L 1310.5,204.0 L 1318.0,203.0 L 1326.0,203.0 L 1333.8,203.2 L 1341.1,203.9 L 1349.0,204.0 L 1357.0,204.0 L 1365.0,204.0 L 1373.0,204.0 L 1380.5,204.5 L 1387.8,205.4 L 1395.3,206.4 L 1403.0,207.0 L 1411.0,207.0 L 1418.8,206.5 L 1426.2,205.5 L 1434.0,205.0 L 1442.0,205.0 L 1449.8,205.2 L 1457.2,205.8 L 1464.6,207.7 L 1471.8,210.6 L 1477.9,215.5 L 1483.5,221.0 L 1488.2,227.1 L 1492.7,233.3 L 1496.0,240.0 L 1496.9,247.7 L 1499.2,254.9 L 1501.0,262.0 L 1501.0,270.0 L 1500.1,277.5 L 1498.1,284.6 L 1494.5,291.2 L 1491.2,298.3 L 1487.3,305.1 L 1482.7,311.3 L 1477.2,316.5 L 1470.6,320.1 L 1463.8,322.5 L 1456.5,323.5 L 1449.2,324.5 L 1442.2,326.4 L 1435.0,328.0 L 1427.0,328.0 L 1420.3,330.7 L 1413.0,332.0 L 1405.3,332.7 L 1398.2,334.2 L 1391.0,335.0 L 1383.0,335.0 L 1375.4,335.4 L 1367.9,335.9 L 1360.0,336.0 L 1352.3,335.7 L 1345.0,335.0 L 1337.7,334.3 L 1330.0,334.0 L 1322.4,333.1 L 1315.0,332.0 L 1307.0,332.0 L 1299.0,332.0 L 1291.6,330.7 L 1284.0,330.0 L 1276.0,330.0 L 1268.0,330.0 L 1260.0,330.0 L 1252.1,329.8 L 1245.0,328.0 L 1238.0,327.0 L 1230.6,323.9 L 1223.3,321.2 L 1216.0,319.0 L 1208.7,316.3 L 1201.3,314.0 L 1194.0,312.0 L 1186.0,312.0 L 1178.0,312.0 L 1170.0,312.0 L 1162.1,311.9 L 1154.5,311.5 L 1147.0,311.0 L 1140.8,314.6 L 1133.7,317.8 L 1126.6,321.2 L 1119.3,324.3 L 1112.0,327.0 L 1106.0,332.0 L 1100.0,337.0 L 1094.4,342.6 L 1088.2,347.6 L 1081.8,352.4 L 1076.7,358.4 L 1072.2,364.8 L 1068.4,371.2 L 1062.0,376.0 L 1055.8,380.3 L 1050.6,385.5 L 1046.9,392.3 L 1042.0,398.0 L 1036.7,403.3 L 1032.5,409.8 L 1028.5,416.5 L 1025.3,423.7 L 1022.7,431.1 L 1021.6,438.6 L 1021.1,446.1 L 1020.0,453.5 L 1019.1,460.9 L 1019.8,468.2 L 1022.1,475.2 L 1025.3,481.9 L 1027.8,489.5 L 1030.4,497.1 L 1033.8,504.2 L 1037.5,511.1 L 1039.8,518.6 L 1041.8,526.1 L 1044.9,533.2 L 1048.2,540.2 L 1051.6,547.2 L 1055.1,554.2 L 1060.0,560.0 L 1065.2,565.5 L 1069.8,571.5 L 1075.3,577.0 L 1081.0,582.3 L 1086.6,587.7 L 1091.7,593.5 L 1098.6,596.8 L 1106.2,599.1 L 1113.7,600.3 L 1121.1,600.9 L 1128.3,598.7 L 1135.4,595.6 L 1142.6,592.7 L 1149.7,590.0 L 1156.7,587.1 L 1163.7,583.3 L 1170.5,579.8 L 1177.2,576.4 L 1182.9,571.1 L 1188.6,565.4 L 1193.6,559.2 L 1198.4,552.8 L 1203.1,546.8 L 1207.5,540.4 L 1211.5,533.5 L 1215.5,526.6 L 1220.2,520.4 L 1225.2,514.5 L 1230.0,508.7 L 1234.9,502.8 L 1239.9,496.8 L 1244.7,490.6 L 1249.3,484.4 L 1254.9,479.1 L 1261.2,474.6 L 1267.4,469.7 L 1273.7,464.8 L 1280.2,460.7 L 1287.0,457.0 L 1294.7,456.7 L 1302.3,456.3 L 1309.9,455.8 L 1317.5,453.9 L 1325.0,452.0 L 1332.5,450.6 L 1340.1,449.2 L 1347.6,450.1 L 1355.2,451.4 L 1362.8,451.5 L 1370.5,450.6 L 1378.2,449.7 L 1385.9,449.6 L 1393.4,452.1 L 1400.5,455.3 L 1406.3,460.4 L 1413.5,463.3 L 1421.0,466.0 L 1426.8,471.1 L 1431.5,476.8 L 1435.1,483.4 L 1438.4,490.5 L 1436.8,496.1 L 1430.5,500.3 L 1424.4,504.8 L 1420.0,511.0 L 1412.6,512.2 L 1405.2,513.9 L 1397.7,516.4 L 1390.4,519.5 L 1383.6,523.5 L 1376.5,527.1 L 1369.4,530.5 L 1362.2,533.6 L 1354.8,536.1 L 1347.6,538.7 L 1340.3,540.9 L 1332.9,542.6 L 1325.8,545.4 L 1318.9,548.6 L 1312.8,553.4 L 1306.9,558.5 L 1301.1,563.3 L 1296.5,569.3 L 1292.5,576.1 L 1292.0,584.0 L 1294.5,591.4 L 1298.0,598.3 L 1302.0,605.0 L 1309.4,606.1 L 1317.0,607.0 L 1325.0,607.0 L 1332.8,606.5 L 1340.1,605.2 L 1347.3,602.9 L 1354.7,601.2 L 1362.3,599.8 L 1369.9,599.3 L 1377.5,600.0 L 1385.2,600.7 L 1392.8,601.5 L 1400.3,602.4 L 1407.7,603.8 L 1415.0,606.0 L 1422.6,607.3 L 1430.1,608.7 L 1437.1,611.8 L 1443.9,615.2 L 1451.6,617.2 L 1459.2,619.2 L 1466.5,622.0 L 1473.8,625.3 L 1481.1,628.6 L 1488.3,631.1 L 1494.8,634.9 L 1500.9,639.6 L 1504.5,645.8 L 1505.5,653.2 L 1503.3,659.7 L 1498.7,665.6 L 1495.3,672.4 L 1491.3,679.1 L 1486.9,685.6 L 1482.7,691.9 L 1478.5,698.2 L 1476.6,705.3 L 1474.2,712.6 L 1471.4,720.1 L 1471.6,727.4 L 1471.3,734.8 L 1470.0,742.3 L 1468.6,749.9 L 1466.9,757.3 L 1466.0,765.0 L 1466.0,773.0 L 1466.3,780.7 L 1466.8,788.2 L 1467.0,796.0 L 1466.8,803.9 L 1465.8,811.4 L 1464.8,818.9 L 1463.6,826.3 L 1460.5,832.8 L 1455.6,838.3 L 1448.5,839.5 L 1441.0,840.0 L 1433.0,840.0 L 1425.0,840.0 L 1417.0,840.0 L 1409.0,840.0 L 1401.0,840.0 L 1393.0,840.0 L 1385.0,840.0 L 1377.0,840.0 L 1369.0,840.0 Z"
};

// Initial State of the 3 Competitor Cars
const CAR_DEFS = {
  "Car 1 Red": { id: 1, name: "Car 1 Red", short: "RED", color: "#EF4444", glow: "rgba(239,68,68,0.7)" },
  "Car 2 Blue": { id: 2, name: "Car 2 Blue", short: "BLU", color: "#3B82F6", glow: "rgba(59,130,246,0.7)" },
  "Car 3 Green": { id: 3, name: "Car 3 Green", short: "GRN", color: "#10B981", glow: "rgba(16,185,129,0.7)" }
};

class LiveRaceRadarApp {
  constructor() {
    this.ws = null;
    this.packetCount = 0;
    this.fpsCount = 0;
    this.fpsLastTime = performance.now();
    this.sessionStartTime = Date.now();
    this.selectedCar = "Car 1 Red";

    this.showCenterline = true;
    this.showTags = true;
    this.showTrails = true;
    this.demoMode = false;
    this.demoAnimFrame = null;

    // Active car states with interpolation buffers
    this.cars = {};
    for (const [name, def] of Object.entries(CAR_DEFS)) {
      this.cars[name] = {
        ...def,
        status: "NOT_DETECTED",
        in_tunnel: false,
        lap: 0,
        progress: 0.0,
        speed: 0.0,
        theta: 0.0,
        omega: 0.0,
        x_m: 0.0,
        y_m: 0.0,
        x_px: 1368.0,
        y_px: 840.0,
        // Interpolation targets for liquid 60 FPS
        target_x: 1368.0,
        target_y: 840.0,
        target_theta: 0.0,
        lastUpdate: Date.now(),
        bestLapTime: null,
        lapStartTime: Date.now(),
        trail: []
      };
    }

    this.initDOM();
    this.initSVGPaths();
    this.initEventListeners();
    this.connectWebSocket(document.getElementById("endpoint-input").value);

    // Start 60 FPS Render Loop
    requestAnimationFrame(this.renderLoop.bind(this));

    // Session Clock Timer
    setInterval(this.updateSessionClock.bind(this), 100);
  }

  initDOM() {
    this.dom = {
      wsIndicator: document.getElementById("ws-indicator"),
      wsStatusText: document.getElementById("ws-status-text"),
      streamFps: document.getElementById("stream-fps"),
      packetCounter: document.getElementById("packet-counter"),
      endpointInput: document.getElementById("endpoint-input"),
      btnConnect: document.getElementById("btn-connect"),
      btnDemoToggle: document.getElementById("btn-demo-toggle"),
      demoBtnLabel: document.getElementById("demo-btn-label"),
      raceClock: document.getElementById("race-clock"),
      activeKartsCount: document.getElementById("active-karts-count"),
      leaderLapCount: document.getElementById("leader-lap-count"),
      leaderboardContainer: document.getElementById("leaderboard-container"),
      carsLayer: document.getElementById("cars-layer"),
      trailsLayer: document.getElementById("motion-trails-layer"),
      telemetryCarBadge: document.getElementById("telemetry-car-badge"),
      gSpeed: document.getElementById("g-speed"),
      gSpeedKmh: document.getElementById("g-speed-kmh"),
      gHeading: document.getElementById("g-heading"),
      gHeadingRad: document.getElementById("g-heading-rad"),
      gOmega: document.getElementById("g-omega"),
      gCoordsM: document.getElementById("g-coords-m"),
      gCoordsPx: document.getElementById("g-coords-px"),
      tunnelRoad: document.getElementById("tunnel-road"),
      liveRoad: document.getElementById("live-road"),
      centerlineLive: document.getElementById("track-centerline"),
      centerlineGhost: document.getElementById("track-centerline-ghost")
    };
  }

  initSVGPaths() {
    if (this.dom.tunnelRoad) this.dom.tunnelRoad.setAttribute("d", TRACK_DATA.road_path);
    if (this.dom.liveRoad) this.dom.liveRoad.setAttribute("d", TRACK_DATA.road_path);
    if (this.dom.centerlineLive) this.dom.centerlineLive.setAttribute("d", TRACK_DATA.centerline_path);
    if (this.dom.centerlineGhost) this.dom.centerlineGhost.setAttribute("d", TRACK_DATA.centerline_path);
  }

  initEventListeners() {
    this.dom.btnConnect.addEventListener("click", () => {
      this.connectWebSocket(this.dom.endpointInput.value.trim());
    });

    this.dom.endpointInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        this.connectWebSocket(this.dom.endpointInput.value.trim());
      }
    });

    this.dom.btnDemoToggle.addEventListener("click", () => {
      this.toggleDemoMode();
    });

    document.getElementById("btn-centerline-toggle").addEventListener("click", (e) => {
      this.showCenterline = !this.showCenterline;
      e.target.classList.toggle("active", this.showCenterline);
      this.dom.centerlineLive.style.display = this.showCenterline ? "block" : "none";
      this.dom.centerlineGhost.style.display = this.showCenterline ? "block" : "none";
    });

    document.getElementById("btn-tags-toggle").addEventListener("click", (e) => {
      this.showTags = !this.showTags;
      e.target.classList.toggle("active", this.showTags);
    });

    document.getElementById("btn-trails-toggle").addEventListener("click", (e) => {
      this.showTrails = !this.showTrails;
      e.target.classList.toggle("active", this.showTrails);
      if (!this.showTrails) this.dom.trailsLayer.innerHTML = "";
    });
  }

  // ================= WEBSOCKET & TELEMETRY =================
  connectWebSocket(url) {
    if (this.demoMode) this.toggleDemoMode(); // stop demo if manually connecting
    if (this.ws) {
      try { this.ws.close(); } catch (e) {}
    }

    // Convert http/https to ws/wss if needed
    let wsUrl = url;
    if (wsUrl.startsWith("http://")) wsUrl = "ws://" + wsUrl.substring(7);
    if (wsUrl.startsWith("https://")) wsUrl = "wss://" + wsUrl.substring(8);
    if (!wsUrl.startsWith("ws://") && !wsUrl.startsWith("wss://")) {
      wsUrl = "ws://" + wsUrl;
    }

    this.updateWSStatus("CONNECTING...", "connecting");

    try {
      this.ws = new WebSocket(wsUrl);

      this.ws.onopen = () => {
        this.updateWSStatus("WS CONNECTED (0ms)", "live");
      };

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          this.handleTelemetryData(data);
        } catch (err) {
          console.warn("JSON parse error on packet:", err);
        }
      };

      this.ws.onerror = () => {
        this.updateWSStatus("DISCONNECTED", "disconnected");
      };

      this.ws.onclose = () => {
        this.updateWSStatus("DISCONNECTED", "disconnected");
      };
    } catch (err) {
      this.updateWSStatus("OFFLINE", "disconnected");
    }
  }

  updateWSStatus(text, state) {
    this.dom.wsStatusText.textContent = text;
    this.dom.wsIndicator.className = "pulse-dot " + (state || "");
  }

  handleTelemetryData(data) {
    this.packetCount++;
    this.fpsCount++;
    this.dom.packetCounter.textContent = this.packetCount.toLocaleString();

    // If live telemetry from hybrid_tracking.py starts arriving, auto-disable simulation
    if (this.demoMode) {
      this.toggleDemoMode();
    }

    // Check if packet is single car or bundle
    if (data.car && this.cars[data.car]) {
      this.applyCarTelemetry(data.car, data);
    } else {
      for (const [key, val] of Object.entries(data)) {
        if (this.cars[key]) {
          this.applyCarTelemetry(key, val);
        }
      }
    }
  }

  applyCarTelemetry(carName, pkt) {
    const car = this.cars[carName];
    if (!car) return;

    car.status = pkt.status || "VISIBLE";
    if (pkt.in_tunnel !== undefined) {
      car.in_tunnel = Boolean(pkt.in_tunnel);
    } else {
      car.in_tunnel = Boolean(pkt.x_px && pkt.x_px < 895);
    }
    car.speed = Number(pkt.speed || 0.0);
    car.omega = Number(pkt.omega || 0.0);
    car.x_m = Number(pkt.x_m || 0.0);
    car.y_m = Number(pkt.y_m || 0.0);

    // Lap counting & times
    const newLap = Number(pkt.lap || 0);
    if (newLap > car.lap) {
      const now = Date.now();
      const lapTime = (now - car.lapStartTime) / 1000;
      if (!car.bestLapTime || lapTime < car.bestLapTime) {
        car.bestLapTime = lapTime;
      }
      car.lapStartTime = now;
      car.lap = newLap;
    }
    car.progress = Math.min(100.0, Math.max(0.0, Number(pkt.progress || 0.0)));

    // Coordinates update with lerp target (clamped to track canvas bounds)
    if (pkt.x_px != null && pkt.y_px != null) {
      car.target_x = Math.max(20, Math.min(1780, Number(pkt.x_px)));
      car.target_y = Math.max(20, Math.min(980, Number(pkt.y_px)));
    }
    if (pkt.theta != null) {
      car.target_theta = Number(pkt.theta);
    }
    car.lastUpdate = Date.now();
  }

  // ================= 60 FPS RENDER LOOP =================
  renderLoop(now) {
    // 1. Calculate FPS
    if (now - this.fpsLastTime >= 1000) {
      this.dom.streamFps.textContent = `${this.fpsCount} FPS`;
      this.fpsCount = 0;
      this.fpsLastTime = now;
    }

    // 2. Interpolate car positions (smooth lerp 0.24)
    for (const car of Object.values(this.cars)) {
      if (car.status !== "NOT_DETECTED" || this.demoMode) {
        // If car re-emerged or jumped across distance, snap instantly
        const jumpDist = Math.hypot(car.target_x - car.x_px, car.target_y - car.y_px);
        if (jumpDist > 140) {
          car.x_px = car.target_x;
          car.y_px = car.target_y;
          car.trail = [];
        } else {
          car.x_px += (car.target_x - car.x_px) * 0.24;
          car.y_px += (car.target_y - car.y_px) * 0.24;
        }

        // Angle lerp with wrapping
        let diff = car.target_theta - car.theta;
        while (diff < -Math.PI) diff += Math.PI * 2;
        while (diff > Math.PI) diff -= Math.PI * 2;
        car.theta += diff * 0.25;

        // Trail recording (only when visible on live track)
        if (this.showTrails && ((car.status === "VISIBLE" && !car.in_tunnel) || this.demoMode)) {
          car.trail.push({ x: car.x_px, y: car.y_px });
          if (car.trail.length > 22) car.trail.shift();
        } else if (car.in_tunnel) {
          car.trail = [];
        }
      }
    }

    // 3. Render SVG Markers & Trails
    this.renderSVGCars();

    // 4. Update Leaderboard Rankings
    this.updateLeaderboardUI();

    // 5. Update Telemetry Deep Gauges
    this.updateDeepGauges();

    requestAnimationFrame(this.renderLoop.bind(this));
  }

  renderSVGCars() {
    let carsHTML = "";
    let trailsHTML = "";

    for (const car of Object.values(this.cars)) {
      if (car.status === "NOT_DETECTED" && !this.demoMode) continue;

      const px = Math.round(car.x_px);
      const py = Math.round(car.y_px);
      const isExiting = car.status === "EXITING_TUNNEL";
      const isInTunnel = !isExiting && (car.status === "IN_TUNNEL" || car.in_tunnel);
      const opacity = isInTunnel ? "0.45" : "1.0";
      const rotDeg = Math.round((car.theta * 180) / Math.PI);

      // Render Motion Trail
      if (this.showTrails && car.trail.length > 1) {
        const pointsStr = car.trail.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
        trailsHTML += `<polyline points="${pointsStr}" fill="none" stroke="${car.color}" stroke-width="3" stroke-linecap="round" opacity="0.3" stroke-dasharray="4 4"/>`;
      }

      // Render Car Body & Direction Pointer
      carsHTML += `
        <g class="kart-marker-group" transform="translate(${px}, ${py})" opacity="${opacity}" style="cursor: pointer;" onclick="window.app.selectCar('${car.name}')">
          <!-- Pulse Ping if in tunnel -->
          ${isInTunnel ? `<circle r="24" fill="none" stroke="#A855F7" stroke-width="2" opacity="0.8"><animate attributeName="r" values="14;28;14" dur="1.8s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.8;0.1;0.8" dur="1.8s" repeatCount="indefinite"/></circle>` : ""}

          <!-- Outer Glow & Car Base -->
          <circle r="18" fill="${car.color}" opacity="0.22" filter="url(#glow-cyan)"/>
          <circle r="13" fill="${car.color}" stroke="#FFFFFF" stroke-width="2.5"/>

          <!-- Cockpit Ring -->
          <circle r="6" fill="#0B101D"/>
          <text x="0" y="3.5" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8" font-weight="800" fill="#FFFFFF">${car.id}</text>

          <!-- Orientation Pointer Arrow -->
          <g transform="rotate(${rotDeg})">
            <line x1="0" y1="0" x2="22" y2="0" stroke="#FACC15" stroke-width="3.5" stroke-linecap="round"/>
            <polygon points="22,-4 28,0 22,4" fill="#FACC15"/>
          </g>

          <!-- Car Label Tag -->
          ${this.showTags ? `
            <g transform="translate(18, -14)">
              <rect x="0" y="-12" width="105" height="24" rx="4" fill="#09101C" stroke="${car.color}" stroke-width="1.2" opacity="0.92"/>
              <text x="6" y="2" font-family="'Chakra Petch', sans-serif" font-size="9.5" font-weight="700" fill="#FFFFFF">${car.name}</text>
              <text x="6" y="11" font-family="'JetBrains Mono', monospace" font-size="7.5" font-weight="600" fill="${isInTunnel ? '#C084FC' : (isExiting ? '#FACC15' : '#38BDF8')}">${isInTunnel ? '[IN TUNNEL]' : (isExiting ? '[EXITING TUNNEL ►]' : `${car.speed.toFixed(1)}m/s • ${car.progress.toFixed(0)}%`)}</text>
            </g>
          ` : ""}
        </g>
      `;
    }

    this.dom.trailsLayer.innerHTML = trailsHTML;
    this.dom.carsLayer.innerHTML = carsHTML;
  }

  // ================= LEADERBOARD UI =================
  updateLeaderboardUI() {
    // Sort cars by Lap (descending), then Progress % (descending)
    const sorted = Object.values(this.cars).sort((a, b) => {
      if (b.lap !== a.lap) return b.lap - a.lap;
      return b.progress - a.progress;
    });

    const leader = sorted[0];
    this.dom.leaderLapCount.textContent = `L${leader ? leader.lap : 1}`;

    const activeCount = sorted.filter((c) => c.status !== "NOT_DETECTED" || this.demoMode).length;
    this.dom.activeKartsCount.textContent = `${activeCount} / 3`;

    let html = "";
    sorted.forEach((car, index) => {
      const pos = index + 1;
      const rankClass = pos === 1 ? "gold" : pos === 2 ? "silver" : "bronze";
      const cardRankClass = pos === 1 ? "p1" : pos === 2 ? "p2" : "p3";

      // Status Badge
      let statusClass = "visible";
      let statusLabel = car.status;
      if (car.in_tunnel || (car.x_px && car.x_px < 900)) {
        statusClass = "tunnel";
        statusLabel = "IN TUNNEL";
      } else if (car.status === "ENTERING_TUNNEL") {
        statusClass = "entering";
        statusLabel = "ENTERING";
      } else if (car.status === "EXITING_TUNNEL") {
        statusClass = "exiting";
        statusLabel = "EXITING";
      } else if (car.status === "NOT_DETECTED" && !this.demoMode) {
        statusClass = "not-detected";
        statusLabel = "STANDBY";
      }

      // Gap calculation
      let gapStr = "LEADER";
      if (pos > 1) {
        if (leader.lap > car.lap) {
          const diffLaps = leader.lap - car.lap;
          gapStr = `+${diffLaps} LAP${diffLaps > 1 ? "S" : ""}`;
        } else {
          const diffProgress = leader.progress - car.progress;
          const approxGapSec = (diffProgress * 0.18).toFixed(1);
          gapStr = `+${approxGapSec}s`;
        }
      }

      html += `
        <div class="kart-card ${cardRankClass} ${this.selectedCar === car.name ? 'selected' : ''}" onclick="window.app.selectCar('${car.name}')">
          <div class="kart-card-header">
            <div class="kart-identity">
              <span class="rank-badge ${rankClass}">P${pos}</span>
              <div class="kart-name-wrap">
                <span class="kart-name">
                  <span class="kart-color-dot" style="background: ${car.color}; box-shadow: 0 0 8px ${car.glow};"></span>
                  ${car.name}
                </span>
              </div>
            </div>
            <span class="kart-status-badge ${statusClass}">${statusLabel}</span>
          </div>

          <!-- Progress Bar -->
          <div class="kart-progress-bar-wrap">
            <div class="kart-progress-bar" style="width: ${car.progress.toFixed(1)}%; background: linear-gradient(90deg, ${car.color}, #00E5FF);"></div>
          </div>

          <!-- 4-Metrics Cell Grid -->
          <div class="kart-metrics-row">
            <div class="metric-cell">
              <span class="label">LAP</span>
              <span class="val">#${car.lap}</span>
            </div>
            <div class="metric-cell">
              <span class="label">PROG</span>
              <span class="val">${car.progress.toFixed(0)}%</span>
            </div>
            <div class="metric-cell">
              <span class="label">SPEED</span>
              <span class="val">${car.speed.toFixed(1)} <small>m/s</small></span>
            </div>
            <div class="metric-cell">
              <span class="label">GAP</span>
              <span class="val" style="color: ${pos === 1 ? '#FACC15' : '#94A3B8'}">${gapStr}</span>
            </div>
          </div>
        </div>
      `;
    });

    this.dom.leaderboardContainer.innerHTML = html;
  }

  selectCar(name) {
    if (this.cars[name]) {
      this.selectedCar = name;
      this.dom.telemetryCarBadge.textContent = name.toUpperCase();
      this.dom.telemetryCarBadge.style.borderColor = this.cars[name].color;
      this.dom.telemetryCarBadge.style.color = this.cars[name].color;
    }
  }

  updateDeepGauges() {
    const car = this.cars[this.selectedCar] || Object.values(this.cars)[0];
    if (!car) return;

    this.dom.gSpeed.innerHTML = `${car.speed.toFixed(2)} <small>m/s</small>`;
    this.dom.gSpeedKmh.textContent = `${(car.speed * 3.6).toFixed(1)} km/h`;

    const deg = Math.round((car.theta * 180) / Math.PI);
    this.dom.gHeading.textContent = `${deg}°`;
    this.dom.gHeadingRad.textContent = `${car.theta.toFixed(2)} rad`;

    this.dom.gOmega.innerHTML = `${car.omega.toFixed(2)} <small>rad/s</small>`;
    this.dom.gCoordsM.innerHTML = `${car.x_m.toFixed(2)}, ${car.y_m.toFixed(2)} <small>m</small>`;
    this.dom.gCoordsPx.textContent = `${Math.round(car.x_px)}px, ${Math.round(car.y_px)}px`;
  }

  updateSessionClock() {
    const elapsedMs = Date.now() - this.sessionStartTime;
    const m = Math.floor(elapsedMs / 60000);
    const s = Math.floor((elapsedMs % 60000) / 1000);
    const ms = Math.floor((elapsedMs % 1000) / 100);
    this.dom.raceClock.textContent = `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${ms}`;
  }

  // ================= DEMO / SIMULATION MODE =================
  toggleDemoMode() {
    this.demoMode = !this.demoMode;
    this.dom.btnDemoToggle.classList.toggle("active", this.demoMode);
    this.dom.demoBtnLabel.textContent = this.demoMode ? "STOP SIMULATION" : "SIMULATE RACE";

    if (this.demoMode) {
      this.updateWSStatus("DEMO SIMULATION ACTIVE", "live");
      this.initDemoSimulation();
    } else {
      this.updateWSStatus("DISCONNECTED", "disconnected");
    }
  }

  initDemoSimulation() {
    // Generate waypoints along the centerline for realistic path following
    const waypoints = [
      [1368, 840], [1200, 840], [1050, 840], [920, 825],
      // Tunnel entrance 1
      [870, 780], [855, 740], [870, 710],
      // Exit portal 1
      [930, 720], [1050, 760], [1160, 750], [1150, 715], [1020, 650], [960, 595], [925, 520],
      // Tunnel entrance 2 (Main loop)
      [860, 460], [780, 390], [670, 280], [530, 220], [380, 185], [260, 220], [255, 340], [258, 430],
      [310, 500], [420, 570], [440, 610], [350, 690], [250, 780], [260, 835], [380, 838],
      [540, 770], [680, 690], [800, 625], [860, 500],
      // Re-emerge to Right Half
      [930, 360], [1030, 206], [1200, 205], [1370, 204], [1480, 220], [1500, 270], [1440, 325],
      [1250, 330], [1140, 312], [1060, 375], [1020, 450], [1050, 550], [1130, 595], [1210, 530],
      [1300, 456], [1410, 465], [1420, 505], [1330, 542], [1295, 585], [1380, 600], [1480, 625],
      [1500, 655], [1470, 750], [1466, 820], [1368, 840]
    ];

    // Car simulation parameters
    const simCars = [
      { name: "Car 1 Red", speedBase: 1.8, progIndex: 0, lap: 1 },
      { name: "Car 2 Blue", speedBase: 1.65, progIndex: 8, lap: 1 },
      { name: "Car 3 Green", speedBase: 1.72, progIndex: 16, lap: 1 }
    ];

    const runSimStep = () => {
      if (!this.demoMode) return;

      for (const sim of simCars) {
        sim.progIndex = (sim.progIndex + 0.18 * sim.speedBase) % waypoints.length;
        const i1 = Math.floor(sim.progIndex);
        const i2 = (i1 + 1) % waypoints.length;
        const frac = sim.progIndex - i1;

        const p1 = waypoints[i1];
        const p2 = waypoints[i2];
        const x = p1[0] + (p2[0] - p1[0]) * frac;
        const y = p1[1] + (p2[1] - p1[1]) * frac;
        const theta = Math.atan2(p2[1] - p1[1], p2[0] - p1[0]);

        const inTunnel = x < 900;
        let status = "VISIBLE";
        if (inTunnel) {
          status = "IN_TUNNEL";
        } else if (x >= 900 && x < 960 && p2[0] < p1[0]) {
          status = "ENTERING_TUNNEL";
        } else if (x >= 900 && x < 970 && p2[0] > p1[0]) {
          status = "EXITING_TUNNEL";
        }

        const progress = (sim.progIndex / waypoints.length) * 100.0;
        if (progress < 2.0 && sim.lastProgress > 95.0) {
          sim.lap++;
        }
        sim.lastProgress = progress;

        this.applyCarTelemetry(sim.name, {
          car: sim.name,
          x_px: x,
          y_px: y,
          x_m: Number((x * 0.3048 / 100).toFixed(2)),
          y_m: Number((y * 0.3048 / 100).toFixed(2)),
          theta: theta,
          speed: sim.speedBase + (Math.sin(sim.progIndex) * 0.3),
          omega: 0.05,
          status: status,
          in_tunnel: inTunnel,
          progress: progress,
          lap: sim.lap
        });
      }

      this.packetCount += 3;
      this.fpsCount += 3;
      setTimeout(runSimStep, 33); // 30 Hz updates
    };

    runSimStep();
  }
}

// Global bootstrap on DOM ready
document.addEventListener("DOMContentLoaded", () => {
  window.app = new LiveRaceRadarApp();
});
