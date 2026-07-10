-- ============================================================================
-- 项目：基于知识图谱的中医药诊疗智能体
-- 说明：基础样例数据 — 10 味药材 + 5 首方剂 + 症状/证候 + 关系 + 方剂组成
-- 注意：执行前请确保已运行 02-create-tables.sql
-- ============================================================================

USE tcm_knowledge;

-- ============================================================================
-- Part 1: 药材实体（10 条）
-- ============================================================================

INSERT INTO entities (entity_type, name, pinyin, latin_name, description, properties, source, status, sort_order) VALUES
(
    'herb', '麻黄', 'Ma Huang', 'Ephedrae Herba',
    '麻黄科植物草麻黄、中麻黄或木贼麻黄的干燥草质茎。具有发汗解表、宣肺平喘、利水消肿的功效。',
    JSON_OBJECT(
        'nature', '温',
        'taste', JSON_ARRAY('辛', '微苦'),
        'meridian_tropism', JSON_ARRAY('肺', '膀胱'),
        'toxicity', '无毒',
        'dosage_min', 2.0,
        'dosage_max', 9.0,
        'dosage_unit', 'g',
        'processing_method', '生用或蜜炙',
        'origin', '内蒙古、甘肃、新疆',
        'plant_part', '草质茎'
    ),
    '中国药典2020版', 'published', 1
),
(
    'herb', '桂枝', 'Gui Zhi', 'Cinnamomi Ramulus',
    '樟科植物肉桂的干燥嫩枝。具有发汗解肌、温通经脉、助阳化气的功效。',
    JSON_OBJECT(
        'nature', '温',
        'taste', JSON_ARRAY('辛', '甘'),
        'meridian_tropism', JSON_ARRAY('心', '肺', '膀胱'),
        'toxicity', '无毒',
        'dosage_min', 3.0,
        'dosage_max', 9.0,
        'dosage_unit', 'g',
        'processing_method', '生用',
        'origin', '广东、广西、云南',
        'plant_part', '嫩枝'
    ),
    '中国药典2020版', 'published', 2
),
(
    'herb', '杏仁', 'Xing Ren', 'Armeniacae Semen Amarum',
    '蔷薇科植物山杏、西伯利亚杏、东北杏或杏的干燥成熟种子。具有降气止咳平喘、润肠通便的功效。',
    JSON_OBJECT(
        'nature', '微温',
        'taste', JSON_ARRAY('苦'),
        'meridian_tropism', JSON_ARRAY('肺', '大肠'),
        'toxicity', '有小毒',
        'dosage_min', 4.5,
        'dosage_max', 9.0,
        'dosage_unit', 'g',
        'processing_method', '燀去皮，打碎入煎',
        'origin', '全国各地',
        'plant_part', '成熟种子'
    ),
    '中国药典2020版', 'published', 3
),
(
    'herb', '甘草', 'Gan Cao', 'Glycyrrhizae Radix et Rhizoma',
    '豆科植物甘草、胀果甘草或光果甘草的干燥根和根茎。具有补脾益气、清热解毒、祛痰止咳、缓急止痛、调和诸药的功效。',
    JSON_OBJECT(
        'nature', '平',
        'taste', JSON_ARRAY('甘'),
        'meridian_tropism', JSON_ARRAY('心', '肺', '脾', '胃'),
        'toxicity', '无毒',
        'dosage_min', 1.5,
        'dosage_max', 9.0,
        'dosage_unit', 'g',
        'processing_method', '生用或蜜炙',
        'origin', '内蒙古、甘肃、宁夏',
        'plant_part', '根和根茎'
    ),
    '中国药典2020版', 'published', 4
),
(
    'herb', '石膏', 'Shi Gao', 'Gypsum Fibrosum',
    '硫酸盐类矿物硬石膏族石膏，主含含水硫酸钙（CaSO₄·2H₂O）。具有清热泻火、除烦止渴的功效。',
    JSON_OBJECT(
        'nature', '大寒',
        'taste', JSON_ARRAY('甘', '辛'),
        'meridian_tropism', JSON_ARRAY('肺', '胃'),
        'toxicity', '无毒',
        'dosage_min', 15.0,
        'dosage_max', 60.0,
        'dosage_unit', 'g',
        'processing_method', '打碎先煎',
        'origin', '湖北、安徽、河南',
        'plant_part', '矿物'
    ),
    '中国药典2020版', 'published', 5
),
(
    'herb', '知母', 'Zhi Mu', 'Anemarrhenae Rhizoma',
    '百合科植物知母的干燥根茎。具有清热泻火、滋阴润燥的功效。',
    JSON_OBJECT(
        'nature', '寒',
        'taste', JSON_ARRAY('苦', '甘'),
        'meridian_tropism', JSON_ARRAY('肺', '胃', '肾'),
        'toxicity', '无毒',
        'dosage_min', 6.0,
        'dosage_max', 12.0,
        'dosage_unit', 'g',
        'processing_method', '生用或盐炙',
        'origin', '河北、山西、内蒙古',
        'plant_part', '根茎'
    ),
    '中国药典2020版', 'published', 6
),
(
    'herb', '黄芪', 'Huang Qi', 'Astragali Radix',
    '豆科植物蒙古黄芪或膜荚黄芪的干燥根。具有补气升阳、固表止汗、利水消肿、生津养血、行滞通痹、托毒排脓、敛疮生肌的功效。',
    JSON_OBJECT(
        'nature', '温',
        'taste', JSON_ARRAY('甘'),
        'meridian_tropism', JSON_ARRAY('肺', '脾'),
        'toxicity', '无毒',
        'dosage_min', 9.0,
        'dosage_max', 30.0,
        'dosage_unit', 'g',
        'processing_method', '生用或蜜炙',
        'origin', '内蒙古、山西、甘肃',
        'plant_part', '根'
    ),
    '中国药典2020版', 'published', 7
),
(
    'herb', '防风', 'Fang Feng', 'Saposhnikoviae Radix',
    '伞形科植物防风的干燥根。具有祛风解表、胜湿止痛、止痉的功效。',
    JSON_OBJECT(
        'nature', '温',
        'taste', JSON_ARRAY('辛', '甘'),
        'meridian_tropism', JSON_ARRAY('膀胱', '肝', '脾'),
        'toxicity', '无毒',
        'dosage_min', 4.5,
        'dosage_max', 9.0,
        'dosage_unit', 'g',
        'processing_method', '生用',
        'origin', '黑龙江、吉林、内蒙古',
        'plant_part', '根'
    ),
    '中国药典2020版', 'published', 8
),
(
    'herb', '芍药', 'Shao Yao', 'Paeoniae Radix Alba',
    '毛茛科植物芍药的干燥根（白芍）。具有养血调经、敛阴止汗、柔肝止痛、平抑肝阳的功效。',
    JSON_OBJECT(
        'nature', '微寒',
        'taste', JSON_ARRAY('苦', '酸'),
        'meridian_tropism', JSON_ARRAY('肝', '脾'),
        'toxicity', '无毒',
        'dosage_min', 6.0,
        'dosage_max', 15.0,
        'dosage_unit', 'g',
        'processing_method', '生用或炒用',
        'origin', '浙江、安徽、四川',
        'plant_part', '根'
    ),
    '中国药典2020版', 'published', 9
),
(
    'herb', '生姜', 'Sheng Jiang', 'Zingiberis Rhizoma Recens',
    '姜科植物姜的新鲜根茎。具有解表散寒、温中止呕、化痰止咳、解鱼蟹毒的功效。',
    JSON_OBJECT(
        'nature', '微温',
        'taste', JSON_ARRAY('辛'),
        'meridian_tropism', JSON_ARRAY('肺', '脾', '胃'),
        'toxicity', '无毒',
        'dosage_min', 3.0,
        'dosage_max', 9.0,
        'dosage_unit', 'g',
        'processing_method', '鲜品切片',
        'origin', '全国各地',
        'plant_part', '新鲜根茎'
    ),
    '中国药典2020版', 'published', 10
);


-- ============================================================================
-- Part 2: 方剂实体（5 条）
-- ============================================================================

INSERT INTO entities (entity_type, name, pinyin, description, properties, source, status, sort_order) VALUES
(
    'prescription', '麻黄汤', 'Ma Huang Tang',
    '伤寒论经典方，辛温解表之峻剂。主治外感风寒表实证，症见恶寒发热、头身疼痛、无汗而喘、脉浮紧。',
    JSON_OBJECT(
        'source_text', '伤寒论',
        'author', '张仲景',
        'dosage_form', '汤剂',
        'usage_method', '以水九升，先煮麻黄减二升，去上沫，纳诸药，煮取二升半，去滓，温服八合。覆取微似汗，不须啜粥。',
        'precautions', '表虚自汗、外感风热、体虚外感、产后及出血病人均忌用。不宜久服，汗出即止。',
        'category', '解表剂',
        'sub_category', '辛温解表'
    ),
    '伤寒论', 'published', 1
),
(
    'prescription', '桂枝汤', 'Gui Zhi Tang',
    '伤寒论第一方，解肌发表、调和营卫。主治外感风寒表虚证，症见头痛发热、汗出恶风、鼻鸣干呕、脉浮缓。',
    JSON_OBJECT(
        'source_text', '伤寒论',
        'author', '张仲景',
        'dosage_form', '汤剂',
        'usage_method', '以水七升，微火煮取三升，去滓，适寒温，服一升。服已须臾，啜热稀粥一升余，以助药力。温覆令一时许，遍身微似有汗者益佳。',
        'precautions', '外感风寒表实证（无汗、脉浮紧）忌用。温病初起、里热炽盛者不宜。服药期间禁生冷、黏滑、肉面、五辛、酒酪、臭恶等物。',
        'category', '解表剂',
        'sub_category', '辛温解表'
    ),
    '伤寒论', 'published', 2
),
(
    'prescription', '白虎汤', 'Bai Hu Tang',
    '伤寒论中清热生津之祖方。主治阳明气分热盛证，症见壮热面赤、烦渴引饮、汗出恶热、脉洪大有力。',
    JSON_OBJECT(
        'source_text', '伤寒论',
        'author', '张仲景',
        'dosage_form', '汤剂',
        'usage_method', '以水一斗，煮米熟汤成，去滓，温服一升，日三服。',
        'precautions', '表证未解、无汗恶寒者忌用。脉浮细或沉者不宜。脾胃虚寒者慎用。',
        'category', '清热剂',
        'sub_category', '清气分热'
    ),
    '伤寒论', 'published', 3
),
(
    'prescription', '玉屏风散', 'Yu Ping Feng San',
    '益气固表之代表方。主治表虚自汗证，症见汗出恶风、面色㿠白、舌淡苔薄白、脉浮虚。亦治虚人腠理不固、易感风邪。',
    JSON_OBJECT(
        'source_text', '丹溪心法',
        'author', '朱震亨',
        'dosage_form', '散剂',
        'usage_method', '上药研为粗末，每服三钱（9g），水一盏半，加大枣一枚，煎至七分，去滓，食后热服。',
        'precautions', '外感实证、邪盛无汗者不宜使用。阴虚盗汗者慎用。',
        'category', '补益剂',
        'sub_category', '补气'
    ),
    '丹溪心法', 'published', 4
),
(
    'prescription', '小青龙汤', 'Xiao Qing Long Tang',
    '伤寒论中外寒内饮之代表方。主治外寒内饮证，症见恶寒发热、无汗、喘咳、痰白清稀、甚则喘息不得卧，或肢体浮肿、舌苔白滑、脉浮紧。',
    JSON_OBJECT(
        'source_text', '伤寒论',
        'author', '张仲景',
        'dosage_form', '汤剂',
        'usage_method', '以水一斗，先煮麻黄减二升，去上沫，纳诸药，煮取三升，去滓，温服一升。',
        'precautions', '阴虚干咳无痰者忌用。外感风热、痰热咳嗽者不宜。不宜久服，中病即止。',
        'category', '解表剂',
        'sub_category', '辛温解表'
    ),
    '伤寒论', 'published', 5
);


-- ============================================================================
-- Part 3: 症状实体（8 条）
-- ============================================================================

INSERT INTO entities (entity_type, name, pinyin, description, properties, source, status, sort_order) VALUES
(
    'symptom', '发热', 'Fa Re',
    '体温升高，自觉全身或局部发热的症状。外感发热多起病急，内伤发热多起病缓。',
    JSON_OBJECT('location', '全身', 'nature', '发热', 'severity', '中', 'onset', '急性'),
    '中医诊断学', 'published', 1
),
(
    'symptom', '恶寒', 'Wu Han',
    '患者自觉怕冷，虽加衣被或近火取暖而寒冷不缓解的症状。为外感表证的重要指征。',
    JSON_OBJECT('location', '全身', 'nature', '畏寒', 'severity', '中', 'onset', '急性'),
    '中医诊断学', 'published', 2
),
(
    'symptom', '无汗', 'Wu Han（无汗）',
    '当出汗时不出汗的症状。外感风寒表实证多见无汗而伴恶寒发热、脉浮紧。',
    JSON_OBJECT('location', '全身皮肤', 'nature', '无汗', 'severity', '中', 'onset', '急性'),
    '中医诊断学', 'published', 3
),
(
    'symptom', '头痛', 'Tou Tong',
    '头部疼痛的症状。外感头痛多因外邪侵袭，经络不通所致。',
    JSON_OBJECT('location', '头部', 'nature', '疼痛', 'severity', '中', 'onset', '急性'),
    '中医诊断学', 'published', 4
),
(
    'symptom', '咳嗽', 'Ke Sou',
    '肺气上逆，冲击声门而发出的症状。外感咳嗽多伴有表证，内伤咳嗽多反复发作。',
    JSON_OBJECT('location', '肺系', 'nature', '咳嗽', 'severity', '中', 'onset', '急性'),
    '中医诊断学', 'published', 5
),
(
    'symptom', '汗出', 'Han Chu',
    '非正常出汗的症状。表虚证多见自汗恶风；里热证多见大汗出而热不解。',
    JSON_OBJECT('location', '全身皮肤', 'nature', '汗出', 'severity', '中', 'onset', '随证而异'),
    '中医诊断学', 'published', 6
),
(
    'symptom', '口渴', 'Kou Ke',
    '口中干渴欲饮的症状。热盛伤津则口渴喜冷饮；阳虚不化则口渴不欲饮或喜热饮。',
    JSON_OBJECT('location', '口腔', 'nature', '干渴', 'severity', '重', 'onset', '急性'),
    '中医诊断学', 'published', 7
),
(
    'symptom', '喘息', 'Chuan Xi',
    '呼吸困难、气息急促的症状。实喘多因外邪、痰浊壅肺；虚喘多因肺肾亏虚。',
    JSON_OBJECT('location', '肺系', 'nature', '呼吸困难', 'severity', '重', 'onset', '急性'),
    '中医诊断学', 'published', 8
);


-- ============================================================================
-- Part 4: 证候实体（5 条）
-- ============================================================================

INSERT INTO entities (entity_type, name, pinyin, description, properties, source, status, sort_order) VALUES
(
    'syndrome', '风寒表实证', 'Feng Han Biao Shi Zheng',
    '外感风寒，腠理闭塞，卫阳被遏。以恶寒发热、无汗、头身疼痛、脉浮紧为主要表现的证候。',
    JSON_OBJECT(
        'code', 'SYN001',
        'pathogenesis', '风寒束表，卫阳被遏，腠理闭塞',
        'disease_location', '表（肺卫）',
        'disease_nature', '风寒',
        'tongue', '舌淡红，苔薄白',
        'pulse', '脉浮紧'
    ),
    '中医诊断学', 'published', 1
),
(
    'syndrome', '风寒表虚证', 'Feng Han Biao Xu Zheng',
    '外感风寒，卫气不固，营阴外泄。以发热、汗出恶风、脉浮缓为主要表现的证候。',
    JSON_OBJECT(
        'code', 'SYN002',
        'pathogenesis', '风寒客表，卫气不固，营卫不和',
        'disease_location', '表（营卫）',
        'disease_nature', '风寒',
        'tongue', '舌淡红，苔薄白',
        'pulse', '脉浮缓'
    ),
    '中医诊断学', 'published', 2
),
(
    'syndrome', '阳明气分热盛证', 'Yang Ming Qi Fen Re Sheng Zheng',
    '热入阳明，气分热邪炽盛。以壮热、烦渴、汗出、脉洪大为典型表现的证候。',
    JSON_OBJECT(
        'code', 'SYN003',
        'pathogenesis', '热邪传入阳明气分，正邪剧争，里热炽盛',
        'disease_location', '阳明气分',
        'disease_nature', '实热',
        'tongue', '舌红，苔黄燥',
        'pulse', '脉洪大有力'
    ),
    '中医诊断学', 'published', 3
),
(
    'syndrome', '表虚不固证', 'Biao Xu Bu Gu Zheng',
    '卫气虚弱，腠理不固。以自汗恶风、易感外邪为主要表现的证候。',
    JSON_OBJECT(
        'code', 'SYN004',
        'pathogenesis', '肺脾气虚，卫气不固，腠理疏松',
        'disease_location', '表（卫分）',
        'disease_nature', '气虚',
        'tongue', '舌淡，苔薄白',
        'pulse', '脉浮虚'
    ),
    '中医诊断学', 'published', 4
),
(
    'syndrome', '外寒内饮证', 'Wai Han Nei Yin Zheng',
    '风寒外束，水饮内停。以恶寒发热、无汗、喘咳、痰多清稀为主要表现的证候。',
    JSON_OBJECT(
        'code', 'SYN005',
        'pathogenesis', '风寒外束，水饮内停，肺失宣降',
        'disease_location', '表里同病（肺卫 + 胸膈）',
        'disease_nature', '寒饮',
        'tongue', '舌淡，苔白滑',
        'pulse', '脉浮紧或弦滑'
    ),
    '中医诊断学', 'published', 5
);


-- ============================================================================
-- Part 5: 功效实体（6 条）
-- ============================================================================

INSERT INTO entities (entity_type, name, pinyin, description, properties, source, status, sort_order) VALUES
(
    'effect', '发汗解表', 'Fa Han Jie Biao',
    '通过发汗以祛除在表之外邪的功效。适用于外感表证。',
    JSON_OBJECT('category', '解表', 'sub_category', '辛温解表', 'mechanism', '辛温发散，开腠理发汗以散表寒'),
    '中药学', 'published', 1
),
(
    'effect', '宣肺平喘', 'Xuan Fei Ping Chuan',
    '宣通肺气以平喘息、止咳的功效。适用于肺气不宣之喘咳证。',
    JSON_OBJECT('category', '化痰止咳平喘', 'sub_category', '宣肺平喘', 'mechanism', '宣发肺气，恢复肺之肃降功能'),
    '中药学', 'published', 2
),
(
    'effect', '调和营卫', 'Tiao He Ying Wei',
    '调和营气与卫气的关系，使营卫和谐的功效。适用于营卫不和之证。',
    JSON_OBJECT('category', '解表', 'sub_category', '辛温解表', 'mechanism', '解肌发表，调和人体内外营卫之气'),
    '中药学', 'published', 3
),
(
    'effect', '清热泻火', 'Qing Re Xie Huo',
    '清除气分热邪、泻火除烦的功效。适用于气分热盛证。',
    JSON_OBJECT('category', '清热', 'sub_category', '清气分热', 'mechanism', '寒凉清热，直折气分热邪'),
    '中药学', 'published', 4
),
(
    'effect', '益气固表', 'Yi Qi Gu Biao',
    '补益肺脾之气以固护肌表腠理的效功。适用于表虚自汗、易感风邪之证。',
    JSON_OBJECT('category', '补益', 'sub_category', '补气', 'mechanism', '补益脾肺之气，充实卫气以固护肌表'),
    '中药学', 'published', 5
),
(
    'effect', '温化痰饮', 'Wen Hua Tan Yin',
    '温化体内痰饮水湿的功效。适用于寒饮内停之证。',
    JSON_OBJECT('category', '化痰止咳平喘', 'sub_category', '温化寒痰', 'mechanism', '温药和之，辛温发散以化寒饮'),
    '中药学', 'published', 6
);


-- ============================================================================
-- Part 6: 禁忌实体（3 条）
-- ============================================================================

INSERT INTO entities (entity_type, name, pinyin, description, properties, source, status, sort_order) VALUES
(
    'contraindication', '表虚自汗者禁用麻黄汤', 'Biao Xu Zi Han Zhe Jin Yong Ma Huang Tang',
    '麻黄汤为发汗峻剂，表虚自汗者误用可致大汗亡阳。',
    JSON_OBJECT('category', '证候禁忌', 'target_population', '表虚自汗者', 'severity', '禁用', 'reason', '峻汗伤正，可致大汗亡阳'),
    '伤寒论', 'published', 1
),
(
    'contraindication', '阴虚盗汗者慎用玉屏风散', 'Yin Xu Dao Han Zhe Shen Yong Yu Ping Feng San',
    '玉屏风散性偏温燥，阴虚内热盗汗者不宜单独使用。',
    JSON_OBJECT('category', '证候禁忌', 'target_population', '阴虚盗汗者', 'severity', '慎用', 'reason', '甘温补气，恐助阴虚之内热'),
    '方剂学', 'published', 2
),
(
    'contraindication', '芍药反藜芦', 'Shao Yao Fan Li Lu',
    '中药十八反配伍禁忌之一。',
    JSON_OBJECT('category', '配伍禁忌', 'target_population', null, 'severity', '禁用', 'reason', '十八反配伍禁忌，可能产生毒性或降低药效'),
    '神农本草经', 'published', 3
);


-- ============================================================================
-- Part 7: 方剂-药材组成关系（prescription_compositions）
-- ============================================================================

-- 注意：以下 SQL 中使用的实体 ID 依赖于实际插入后的自增 ID。
-- 在使用变量获取实际 ID 前，先建立变量引用。

-- 创建临时存储过程来获取实体 ID 并插入组成数据
DELIMITER //

CREATE PROCEDURE sp_seed_prescription_compositions()
BEGIN
    DECLARE v_ma_huang_id     BIGINT;
    DECLARE v_gui_zhi_id      BIGINT;
    DECLARE v_xing_ren_id     BIGINT;
    DECLARE v_gan_cao_id      BIGINT;
    DECLARE v_shi_gao_id      BIGINT;
    DECLARE v_zhi_mu_id       BIGINT;
    DECLARE v_huang_qi_id     BIGINT;
    DECLARE v_fang_feng_id    BIGINT;
    DECLARE v_shao_yao_id     BIGINT;
    DECLARE v_sheng_jiang_id  BIGINT;

    DECLARE v_mht_pres_id     BIGINT;
    DECLARE v_gzt_pres_id     BIGINT;
    DECLARE v_bht_pres_id     BIGINT;
    DECLARE v_ypfs_pres_id    BIGINT;
    DECLARE v_xqlt_pres_id    BIGINT;

    -- 获取药材 ID
    SELECT id INTO v_ma_huang_id    FROM entities WHERE entity_type = 'herb' AND name = '麻黄' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_gui_zhi_id     FROM entities WHERE entity_type = 'herb' AND name = '桂枝' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_xing_ren_id    FROM entities WHERE entity_type = 'herb' AND name = '杏仁' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_gan_cao_id     FROM entities WHERE entity_type = 'herb' AND name = '甘草' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_shi_gao_id     FROM entities WHERE entity_type = 'herb' AND name = '石膏' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_zhi_mu_id      FROM entities WHERE entity_type = 'herb' AND name = '知母' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_huang_qi_id    FROM entities WHERE entity_type = 'herb' AND name = '黄芪' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_fang_feng_id   FROM entities WHERE entity_type = 'herb' AND name = '防风' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_shao_yao_id    FROM entities WHERE entity_type = 'herb' AND name = '芍药' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_sheng_jiang_id FROM entities WHERE entity_type = 'herb' AND name = '生姜' AND is_deleted = 0 LIMIT 1;

    -- 获取方剂 ID
    SELECT id INTO v_mht_pres_id    FROM entities WHERE entity_type = 'prescription' AND name = '麻黄汤' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_gzt_pres_id    FROM entities WHERE entity_type = 'prescription' AND name = '桂枝汤' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_bht_pres_id    FROM entities WHERE entity_type = 'prescription' AND name = '白虎汤' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_ypfs_pres_id   FROM entities WHERE entity_type = 'prescription' AND name = '玉屏风散' AND is_deleted = 0 LIMIT 1;
    SELECT id INTO v_xqlt_pres_id   FROM entities WHERE entity_type = 'prescription' AND name = '小青龙汤' AND is_deleted = 0 LIMIT 1;

    -- ==========================================
    -- 麻黄汤：麻黄 9g(君) + 桂枝 6g(臣) + 杏仁 6g(佐) + 甘草 3g(使)
    -- ==========================================
    INSERT INTO prescription_compositions (prescription_id, herb_id, dosage, dosage_unit, role, preparation, sort_order, notes) VALUES
    (v_mht_pres_id, v_ma_huang_id,  9.0, 'g', '君', '先煎去上沫', 1, '发汗解表，宣肺平喘'),
    (v_mht_pres_id, v_gui_zhi_id,   6.0, 'g', '臣', NULL,           2, '解肌发表，助麻黄发汗'),
    (v_mht_pres_id, v_xing_ren_id,  6.0, 'g', '佐', '燀去皮尖',     3, '降利肺气，止咳平喘'),
    (v_mht_pres_id, v_gan_cao_id,   3.0, 'g', '使', NULL,           4, '调和诸药，缓峻烈之性');

    -- ==========================================
    -- 桂枝汤：桂枝 9g(君) + 芍药 9g(臣) + 甘草 6g(佐) + 生姜 9g(佐) + 大枣 3枚(佐)
    -- (大枣暂未在样例数据中，以现有药材填充，实际项目需补充大枣实体)
    -- ==========================================
    INSERT INTO prescription_compositions (prescription_id, herb_id, dosage, dosage_unit, role, sort_order, notes) VALUES
    (v_gzt_pres_id, v_gui_zhi_id,     9.0, 'g', '君', 1, '解肌发表，温通经脉'),
    (v_gzt_pres_id, v_shao_yao_id,    9.0, 'g', '臣', 2, '益阴敛营，和营卫'),
    (v_gzt_pres_id, v_sheng_jiang_id, 9.0, 'g', '佐', 3, '助桂枝辛散表邪'),
    (v_gzt_pres_id, v_gan_cao_id,     6.0, 'g', '佐', 4, '益气和中，合桂枝辛甘化阳，合芍药酸甘化阴');

    -- ==========================================
    -- 白虎汤：石膏 50g(君) + 知母 18g(臣) + 甘草 6g(佐) + 粳米 9g(佐)
    -- (粳米暂未在样例数据中，实际项目需补充)
    -- ==========================================
    INSERT INTO prescription_compositions (prescription_id, herb_id, dosage, dosage_unit, role, preparation, sort_order, notes) VALUES
    (v_bht_pres_id, v_shi_gao_id,  50.0, 'g', '君', '打碎先煎',     1, '清热泻火，除烦止渴'),
    (v_bht_pres_id, v_zhi_mu_id,   18.0, 'g', '臣', NULL,           2, '清热泻火，滋阴润燥'),
    (v_bht_pres_id, v_gan_cao_id,   6.0, 'g', '佐', NULL,           3, '益胃和中，防寒凉伤胃');

    -- ==========================================
    -- 玉屏风散：黄芪 12g(君) + 白术 12g(臣) + 防风 6g(佐)
    -- (白术暂未在样例数据中，实际项目需补充)
    -- ==========================================
    INSERT INTO prescription_compositions (prescription_id, herb_id, dosage, dosage_unit, role, sort_order, notes) VALUES
    (v_ypfs_pres_id, v_huang_qi_id,  12.0, 'g', '君', 1, '大补脾肺之气，固表实卫'),
    (v_ypfs_pres_id, v_fang_feng_id,  6.0, 'g', '佐', 2, '走表祛风，与黄芪相伍固表而不留邪');

    -- ==========================================
    -- 小青龙汤：麻黄 9g(君) + 桂枝 9g(臣) + 干姜 9g + 细辛 3g + 五味子 6g + 半夏 9g + 甘草 6g + 芍药 9g
    -- (干姜/细辛/五味子/半夏暂未在样例中，以现有药材演示)
    -- ==========================================
    INSERT INTO prescription_compositions (prescription_id, herb_id, dosage, dosage_unit, role, preparation, sort_order, notes) VALUES
    (v_xqlt_pres_id, v_ma_huang_id,  9.0, 'g', '君', '先煎去上沫', 1, '发汗解表，宣肺平喘'),
    (v_xqlt_pres_id, v_gui_zhi_id,   9.0, 'g', '臣', NULL,         2, '解肌发表，化气行水'),
    (v_xqlt_pres_id, v_shao_yao_id,  9.0, 'g', '佐', NULL,         3, '益阴和营，防温燥伤阴'),
    (v_xqlt_pres_id, v_gan_cao_id,   6.0, 'g', '使', NULL,         4, '益气和中，调和诸药');

END//

DELIMITER ;

-- 执行存储过程
CALL sp_seed_prescription_compositions();

-- 清理存储过程
DROP PROCEDURE IF EXISTS sp_seed_prescription_compositions;


-- ============================================================================
-- Part 8: 实体别名数据
-- ============================================================================

INSERT INTO entity_aliases (entity_id, alias, alias_type, is_primary) VALUES
-- 麻黄别名
((SELECT id FROM entities WHERE name = '麻黄' AND entity_type = 'herb' LIMIT 1), '龙沙', 'archaic', 0),
((SELECT id FROM entities WHERE name = '麻黄' AND entity_type = 'herb' LIMIT 1), '狗骨', 'common', 0),
-- 桂枝别名
((SELECT id FROM entities WHERE name = '桂枝' AND entity_type = 'herb' LIMIT 1), '柳桂', 'common', 0),
-- 甘草别名
((SELECT id FROM entities WHERE name = '甘草' AND entity_type = 'herb' LIMIT 1), '国老', 'common', 1),
((SELECT id FROM entities WHERE name = '甘草' AND entity_type = 'herb' LIMIT 1), '甜草', 'common', 0),
-- 黄芪别名
((SELECT id FROM entities WHERE name = '黄芪' AND entity_type = 'herb' LIMIT 1), '黄耆', 'archaic', 0),
((SELECT id FROM entities WHERE name = '黄芪' AND entity_type = 'herb' LIMIT 1), '北芪', 'common', 0),
-- 芍药别名
((SELECT id FROM entities WHERE name = '芍药' AND entity_type = 'herb' LIMIT 1), '白芍', 'common', 1);


-- ============================================================================
-- Part 9: 实体关系数据（MySQL 侧冗余快照）
-- ============================================================================

INSERT INTO entity_relations (source_entity_id, target_entity_id, relation_type, relation_label, weight, evidence_level) VALUES
-- 麻黄汤 → 治疗 → 风寒表实证
((SELECT id FROM entities WHERE name = '麻黄汤' AND entity_type = 'prescription' LIMIT 1),
 (SELECT id FROM entities WHERE name = '风寒表实证' AND entity_type = 'syndrome' LIMIT 1),
 'TREATS', '主治', 10.00, 'classic'),

-- 桂枝汤 → 治疗 → 风寒表虚证
((SELECT id FROM entities WHERE name = '桂枝汤' AND entity_type = 'prescription' LIMIT 1),
 (SELECT id FROM entities WHERE name = '风寒表虚证' AND entity_type = 'syndrome' LIMIT 1),
 'TREATS', '主治', 10.00, 'classic'),

-- 白虎汤 → 治疗 → 阳明气分热盛证
((SELECT id FROM entities WHERE name = '白虎汤' AND entity_type = 'prescription' LIMIT 1),
 (SELECT id FROM entities WHERE name = '阳明气分热盛证' AND entity_type = 'syndrome' LIMIT 1),
 'TREATS', '主治', 10.00, 'classic'),

-- 玉屏风散 → 治疗 → 表虚不固证
((SELECT id FROM entities WHERE name = '玉屏风散' AND entity_type = 'prescription' LIMIT 1),
 (SELECT id FROM entities WHERE name = '表虚不固证' AND entity_type = 'syndrome' LIMIT 1),
 'TREATS', '主治', 9.00, 'classic'),

-- 小青龙汤 → 治疗 → 外寒内饮证
((SELECT id FROM entities WHERE name = '小青龙汤' AND entity_type = 'prescription' LIMIT 1),
 (SELECT id FROM entities WHERE name = '外寒内饮证' AND entity_type = 'syndrome' LIMIT 1),
 'TREATS', '主治', 10.00, 'classic');


-- ============================================================================
-- Part 10: 管理用户（默认账号）
-- ============================================================================

-- 密码均为 "abc123" 的 bcrypt 哈希（实际项目使用真实哈希替换）
INSERT INTO users (username, password_hash, email, real_name, role, department, status) VALUES
('admin',     '$2b$12$LJ3m4ys3Gy4e1Kq7K8yCbO9P1x7Z0nMvW3kL5jR6tN8uQ1aB2cD3', 'admin@tcm.edu.cn',   '系统管理员', 'admin',   '信息中心', 'active'),
('zhanglao',  '$2b$12$LJ3m4ys3Gy4e1Kq7K8yCbO9P1x7Z0nMvW3kL5jR6tN8uQ1aB2cD3', 'zhang@tcm.edu.cn',   '张教授',     'teacher', '中医学院', 'active'),
('student01', '$2b$12$LJ3m4ys3Gy4e1Kq7K8yCbO9P1x7Z0nMvW3kL5jR6tN8uQ1aB2cD3', 'student01@tcm.edu.cn', '李同学',     'student', '中医学院', 'active');


-- ============================================================================
-- 执行完毕确认
-- ============================================================================
SELECT '========== 数据统计 ==========' AS '';
SELECT '药材数量：' AS category, COUNT(*) AS count FROM entities WHERE entity_type = 'herb' AND is_deleted = 0
UNION ALL
SELECT '方剂数量：', COUNT(*) FROM entities WHERE entity_type = 'prescription' AND is_deleted = 0
UNION ALL
SELECT '症状数量：', COUNT(*) FROM entities WHERE entity_type = 'symptom' AND is_deleted = 0
UNION ALL
SELECT '证候数量：', COUNT(*) FROM entities WHERE entity_type = 'syndrome' AND is_deleted = 0
UNION ALL
SELECT '功效数量：', COUNT(*) FROM entities WHERE entity_type = 'effect' AND is_deleted = 0
UNION ALL
SELECT '禁忌数量：', COUNT(*) FROM entities WHERE entity_type = 'contraindication' AND is_deleted = 0
UNION ALL
SELECT '方剂组成记录：', COUNT(*) FROM prescription_compositions WHERE is_deleted = 0
UNION ALL
SELECT '实体关系记录：', COUNT(*) FROM entity_relations WHERE is_deleted = 0
UNION ALL
SELECT '实体别名记录：', COUNT(*) FROM entity_aliases WHERE is_deleted = 0
UNION ALL
SELECT '用户账号：', COUNT(*) FROM users WHERE is_deleted = 0;

SELECT '========== 样例数据初始化完成 ==========' AS '';
