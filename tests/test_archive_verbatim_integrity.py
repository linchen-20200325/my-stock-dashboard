"""封存完整性守衛（W-GOV-K2）：HOT1 archive 的 ARCHIVE_VERBATIM 區塊。

釘住全部區塊「id→sha256」清單（只能在尾端追加，不得改動或刪除既有項），
並逐塊驗內容 sha256、id 唯一、BEGIN／END 成對且 id 一致。
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/archive/historical/HANDOFF_HOT1_2026-12-06.md"

_BEGIN = re.compile(r"<!-- ARCHIVE_VERBATIM:BEGIN ([^\n]*?) -->\n")
_END = re.compile(r"<!-- ARCHIVE_VERBATIM:END id=(\S+) -->")
_BLOCK = re.compile(
    r"<!-- ARCHIVE_VERBATIM:BEGIN ([^\n]*?) -->\n(.*?)<!-- ARCHIVE_VERBATIM:END id=(\S+) -->", re.S
)

PINNED = (
    ("h1-index", "a0eb10d7c1cd5799a7d4ba656ff38b95f7cda9a21c6fcc772e3a1df74d14334d"),
    ("h2-1125-a", "ea5f6af686c220106351903b2ccda8fd78ec6cf80aaf18d412b1650bcb113403"),
    ("h3-1125-gov", "4bafab7c6bb0f1128dc1e11867a410da3d17ee5501f28b7d7d6d217e04add14b"),
    ("h4-1125-tail", "6e6138aad3cd4c366f8324d56cf27a80e9b1adf95bd13c342f479c4dedd5a4d2"),
    ("h5-1125-rest", "102ed694cb719bad6186c7212095c5f58726adea1fa70049b803ed68948d26d0"),
    ("h6-1205-checkpoint", "5675ea2d940619c1517fd5a02ff86cee0a9582ce2bf26cf431807b71344b7351"),
    ("h0-index-sentence-orig-L8", "29652e1d08698f5735a6a0d47e98e566f3c1b158cc46898973afa21021cb517a"),
    ("h7-phase1-stage-lines", "34a0e336dfa60c26fa699827b4df5a37bd37d99a224326a8bc5a28dce97425f9"),
    ("h8-state-lines-1207", "465246024f61c9d361ae7158867a63d0d6366ece56119fd5ad5b6d4a6d5a770b"),
    ("h9-state-lines-1207b", "c54213b79de0f6e4d89ab00bba246f93ed2cf022f507fd8a96fc1f8ef57fc2ea"),
    ("h10-state-lines-1207c", "37b86d295add5984ea9be09b91cf958d9d056036ae6d5d61e55dd8f28a52ca86"),
    ("w1-oldui-s1-l7", "7df0e23c38a8090d96f328613281e390cebcec2ca71634ec17375d29f92be55e"),
    ("w1-oldui-s1-l19", "e6d7a9b0221fe817af340e8016638a377eef71683850e0a80022706a16cf8eb8"),
    ("w1-decisions-head-l3", "ff251bba413be897b0a3e4eaef5168e32045a10d5308957d82ab30e0e668cde8"),
    ("h11-state-lines-1207d", "284d11714fe3c010985f241774c71bb39db423adfe03fe286642e516a083fe74"),
    ("w3-active-l61", "e43e0075c7155aa6366831ab967122c46a92c365160972db4c058b3531601501"),
    ("w3-active-l322", "094b59b9eabd3ad4800a74b4297e77f61e786cea9823552e497c46b255bc4318"),
    ("w3-rules-l3-nit", "ace930ca70c495a4797fe37cac9b9f3b2f83bdc8a39b596318c12d254f70e585"),
    ("w3-backlog-m7-l3308", "e0aa1cf7290bb264e0d211ea2d2dd1787c707536656a49c8d8e77ca93efb5aa1"),
    ("w3b-rules-b2a", "1066a1bc2688e8c5e2fa74a030dc129d90285aa2db802d9fc0c635f07347047b"),
    ("w3b-rules-b2b", "6a3a00491a1a248a46de1ebe6e3df5e85eb8f08a9b0ec635967ae3e3cb0dee03"),
    ("w3b-claude-row", "178e13be5b5d4cd7f1f9417a9dfe24232977bf7f8de354b2eaa6b18c749439bf"),
    ("w4-rules-l3", "5f3577244c9e2174b120165a7324a39b5df608146b3d9d687eab9a4b06eb6a04"),
    ("w4-rules-r6-read", "535f46afb4413336229f9790d8206b25763c57a3dffdb71e71add378cabdf0e2"),
    ("w4-v10-hdr", "c166c92229107d1cb2c0667368f03f7e7478056927aed5c24a858fb67fc98362"),
    ("w4-v10-r32", "d3d76550c1e632646ca599f0ed7ae9fe2e99014e10dd90c51f106c9b14fcfd3c"),
    ("w4-v10-r6c", "d50532f3fc659973fb3062531095cae9be1a6f30ea0bb173776a878844154c29"),
    ("w4-v10-r83", "409064ac5f62a93b35bd2766997415f465e61ca4041f5792a78cdc5713549254"),
    ("w4-v10-r35", "97d2acc55a67b7b192cd9712b3270ede125de4e44c613be0274d4d33f274d86c"),
    ("w4-delta-l5", "7007f640172a5ca5588c70e46def8e707666e4b5447938ccbef19bfe02a53e78"),
    ("w4-active-l318", "b40241618b27921e4e302aec5481f61ae945fcfacac8b3da73e6bbdf4ae7fece"),
    ("w4-active-r4", "539fa8d9f5bd495c7ea4799e637be6ce5826b54957b76ff2f66481f125ee0a7b"),
    ("w4-active-l350", "dafccb8bd4160fb1c91a94d96400673da4eb36ebac480659a70904c0de26eecc"),
    ("w4-active-l91", "9e766d6dcb1464382afe3e56283316c458e7f1c8a4888ef28b3ce4aa5badc775"),
    ("w4-backlog-l3310", "c646b7348de74b3941e9c3d8832aac224b4078a8f03389fc361a41d98c84b388"),
    ("w4-handoff-l16", "e6ad37627af27db6ba8eb7741e3a1a86063bad9ca2a61c25fb32b98ce7afe1bc"),
    ("w4-handoff-l22", "1c1f3f0f9eb5b37e434378c6a1f1737f0b94ebcf52d0c858b3a71042bc7c39af"),
    ("w4-handoff-l30", "cb35119a0fa335e72ae8f454c258f4d65a3cd23e060109663547f4abe694bf2a"),
    ("w4-backlog-flaky", "8252dc2b38c537b81f9a8a10abe9d7866cc7089bfc460baea3db2471502ac85e"),
    ("w5-active-r10", "e7c1932e52bc9c98fef5c2ba43c37ac7d3b4ab48af142b37a45f6e509d2c7bbe"),
    ("w5-active-l379", "5abd2670e0ef2280f3b2071c1ac1e4eea46fbfb15310bca8373f214183ce06aa"),
    ("w5-v10-r31", "b20646f86fe9ff7df450ec6843738784b377c657b342da636b107f82404b019a"),
    ("w5-handoff-l24", "68caf882a20222333c009449e7f4a6fd2ce8b79dabfa2ec688c03fadab471e10"),
    ("w6-rules-l981", "e4f975d878a1f87dd037af71ee966debeb473eb2f9146a064204aa7e91395482"),
    ("w6-rules-l982", "c6b342aafb1157869e8a43e5b85bae4019a9027fa8aaeb2655cf10f0236520d3"),
    ("w7-active-l190", "db756593e37684571ef4c46a21acda1e010afd435b297547373f9d51f9a4ba2f"),
    ("w8-rules-l1647", "ebe2550a56a0ec261f811134fbfb5be0c5931eeef50d777ec3239e6975796433"),
    ("w8-rules-l1649", "38c0d3a5e3857de66c9d42da5f21017e496fda93b7b49868f0c7965c19a82891"),
    ("w8-rules-l1653", "32f07931e211190f3830465f72e2a2d30df98b0bf89f1cf60e8f990dc8e5ec58"),
    ("w8-rules-l1130", "575a5b7b1c1621c785629809aff97d1968dff00c3636eca616b289a2e8ee675d"),
    ("w8-rules-l1670", "8ab187884d1418620d1475ab90539582ea22dbd9afb5ea19156279c29e5dcf46"),
    ("w8-rules-l1407", "5bc029dd4997ce1580d82c7615bfd50c8096e20be3bc03a5c1f276e767faa186"),
    ("w8-rules-l1418", "5400dcff9bf65809f4358e7a3f6c2f7e4129541470f9175e7effd6aff71a3d83"),
    ("w8-rules-l1664", "30bbab0f35875c36f2176116abf3c12bf0293e880ff8a34268ed106624b57a67"),
    ("w8-rules-l97", "bd4a464ee31aa67f984616ce4ade7b43036de02b7bfa8615ba3f4c714140c622"),
    ("w8-r7-l8", "871f3b94cd77f12394885d720fc7f94804d1e8d882aae3ae7fceda4b7a98e02e"),
    ("w8-r7-l23", "4c156d53673d3fbd7f090346433f9ac6b6199c47e09d717ddba0986f7b342c3e"),
    ("w8-r7-l27", "d60e1469c699dc97de44bab53340f559ead1807a8ee7425f11c72a4fda204e98"),
    ("w8-r7-l40", "72c5602787abce35d4685a3281460fbfbc1b9ad5800c6b0cc8249304ef596bdd"),
    ("w8-r7-l53", "d580590522759b9efab9610ef457a52b6cc26d0cd5a4dd1f54d9462317992c5b"),
    ("w8-r7-l60", "06740936af827e332a0727f762b90efe49c5c803a805bf31d5321c20396e50b9"),
    ("w8-r7-l61", "d141735756cfa6e70f9080432c326b76cc589333927c380248783ca9e43e9005"),
    ("w8-active-r12", "ad002e20f485c5054744f96004730019296a0ef7692073b83aef233046c5beca"),
    ("w8-backlog-l3636", "45d72e44a3c4f8b182a1a91fd1bad03ac3cac4b83061a098ee2f4d3644cf8790"),
    ("w8-handoff-l24", "0b6d7b4310c22ee3e313bfebb9340848e8a1f19acbb98821e2ba4c9e434a4b08"),
    ("w8-handoff-l16", "86d2c626bd3e8ef65f68ed67d5b426bd4ddfc446cb3f2f028744c209617c64f9"),
    ("w8-handoff-l23", "84fb008fbfb848c66fefbfe5357e2a55357aed60d672e653dab5a9cf9c783a45"),
    ("w8-handoff-l30", "e9041e2a3dff921bcbacf3fce1ac0bfb943932f448c432cfeed5a784b22486f9"),
    ("w10-rules-l1642", "a0a1f418d777eff01079845fa78a40ee4741af7f0ac5eaf4955bc44f9d28d242"),
    ("w10-rules-l1647", "7bea4d3eb21733fb12b620015412bfce48bc86064c600b5f6d76e25e39adee30"),
    ("w10-rules-l801", "1906d8553cecf5fd471359ce4685afd9958403aca77484f4662cdf46bde2fc6f"),
    ("w10-rules-l802", "1c8cc7ab59c16f1d11217b64957199f9e58af14d0940e6c1884abe394adb6aaf"),
    ("w10-rules-l804", "3cb93d7e0c96d297756f61ddf79091704893da160186be5866179c989ec31678"),
    ("w10-rules-l808", "85c2f43b38908f32ad452dc76662c1392a2b92a4d6c6a1f2a660d20d77b79d4d"),
    ("w10-rules-l811", "b335871f4f958f7d62a467b9a7e609e899aa2103cc412856b59942bac7849a17"),
    ("w10-rules-l1000", "88c2b5f057561cdbc9378e277adb19a18eace2ac301bea8a1131ca0054aed0b6"),
    ("w10-rules-l97", "f1d6f7416a6ebe297320647d1ee022ff89beeacecf3327387e3ae2eba04aa3ff"),
    ("w10-rules-l965", "e719e39fd2daeb833ca6e842edcaf58d861bc65919e7384a8cb96427b36a37ed"),
    ("w10-rules-l840", "b36ff78ff3e0459b29953b0b3208ab6d250578505fe85bc0f5d8160a2064e992"),
    ("w10-rules-l827", "7eb6bc8edc6bfe555c0d090e636d798cda95598aff0070efd950d6eedd1716cb"),
    ("w10-rules-l967", "84031ef405887277292b7f30c74d13e9276bf6685ceb55856edf88b86f6c4a24"),
    ("w10-rules-l1053", "8ed3d2e46680a63a2ee0b1b3fca370f2eb87e3bb9d43c90fb50aa6bfb9c0d6d5"),
    ("w10-agent-ux-l22", "0c7c276628f3ed9071e4a6c477fc955a3920a2ae4e617276bddbe9e327864751"),
    ("w10-agent-ux-l33", "a6004264fbf70da5ed48252baae0fc6590774e636d13237e700c0083d06132d2"),
    ("w10-agent-ux-l38", "b556239b91e7f2ae28a993a3ad0e0149ef43df7ec2a385e1d300e69d9d0f14d1"),
    ("w10-agent-di-l32", "11330236c2a9de69194cd26badf7bdf0b2650116be08de8261bb01958e4825ad"),
    ("w10-agent-qa-l49", "885e428e08393d890099b025e8688c9e1f388b1bf6907aa44fff969688328469"),
    ("w10-rules-l19-2", "a8d8dbbdfc0097c613e26c36bb6d0017df2872085770881492cd95c9f10ca2d8"),
    ("w11-rules-l1195", "282f93a27fd2385849c5737cdd4d719c4b093258beb906485c8ad22ccdcc18a0"),
    ("w11-rules-l1453", "36dfeff20904e38e1b22b8200617a4fdcaf2fafa1706759aed0bb08a63ff3cf7"),
    ("w11-rules-l1120", "860a240ce5e99e03e0cb5a3c956a8f32d2a54e89116ca843e3409f1a52ca3fa2"),
    ("w11-rules-l1645", "fb19616f0cd9807fbd0e15a5005efff2e2dccaa8e245b50cf9a8005bc0a8bb8a"),
    ("w11-rules-l1071", "ab8f559debaf0604d39a17871f4abc3eead165bcc9699c3641029e2dc1717a72"),
    ("w11-rules-l1077", "f6a413f696a3a9434827e4c38fd78f4b8838f20e2efe38b0cb3ed5cfcb99cf14"),
    ("w11-rules-l320", "725ab9d182fb8bf8f54051b6c3e13529808aaa645b0cbf6cfe83af99979c2c7c"),
    ("w11-rules-l180", "7cab7eddd27591a79283bd05f51bee31379f900144c6a75576f3379b40ae3e24"),
    ("w11-rules-l433", "ce3284003e1bd7f06c906b1c5c15d6917a245c6fb97e879502e538eafd77b37c"),
    ("w11-rules-l809", "f0e3f876abd2a86116871e6b585bdc92e7f5e1b2220ba1b05b4c971ebb577fdc"),
    ("w11-rules-l810", "70b4a62a364526f42e4964c6a45d377134096b132e4a9459dc7dc8f2894c6322"),
    ("w11-agent-ui-ux-l42", "9768bbdf22e16d53f4314cbfc9fa8cb9d9434e82d539cb1d0acf4e9f369c036b"),
    ("w11-handoff-l4", "461f86313822eb70f6be1d2a658db914245ab83e9fa14e42e422ee9a64b84e82"),
    ("w11-handoff-l47", "c8b7c3342133fd204aeb7360f05e76eaae9342e49574e8caa6d9bf39e57f7b32"),
    ("w11-ps-l360", "dad2ab62d3e589103e1a1226deae5bf838db62e05112fba846e64cbc0be2280f"),
    ("w11-ps-l207", "b0bcb2228fc08dd662d3b39a93519d8dff479264016a9499110c0bc1d3a9584c"),
    ("w11-ps-l731", "109c705ee1ca741565d9e9087b94750fd246e62b7bd635ca3333ad8cede1b2c1"),
    ("w11-ps-l409", "1e7d785978efe8b98510f95a45c52e1a4b6d78c01e99716bc9f4e5064055f251"),
    ("w9-backlog-l3650", "337ac919b140a692ed0265ebc561e0973c8f3694651814d34575d72970099f72"),
    ("w12-rules-l9-2-example", "108d761605d46b4d44132220f1687c4f69d95d60337bfa696362749bb9174269"),
    ("w12-rules-l9-3-format", "fe5205f48761238c874da8ad7770a5d4850971cacf0b8fe5372c9402725db893"),
    ("w12-rules-l9-3-intro", "498aa508b0a97e04a7cce210f000d9a448d9b45d83e18abf5c25d49a82129b71"),
    ("w12-policy-rule10", "61111958c71b746061c4866a83f4c49ca9fe38e8d93e00df6f714e174900e14b"),
    ("w12-backlog-l119", "b267397ddeede656e9bac5f31e07190f8504e4190c0a5f138431c93a63460297"),
    ("w12-ps-l26-body", "5ee521fed5795be4676a3c196d943bfd04bef356984ae53202d60c3c4b76c8b3"),
    ("w12-rules-l214", "86c680fe6f21f942a609ea9229b6e265056918a5f7cb2b1bf9ecd7cd978bb386"),
    ("w12-rules-l813", "f5a768d07cedb696509894bf3b0ea7407eb609aa585f1ffef414785bf34b962a"),
    ("w12-rules-l781", "c40c623dae29c598c66ceabfc68a510da960c3b3b1b27a3286426a22bd2fb337"),
    ("w12-ac-l1", "781a88d2209fb74deff03791ba7f48c0402722f11efb9e032f6a8fba1fdcaf04"),
    ("w12-ac-l3", "202ced502e568951effa73874e97e7dc053d23059a4e1c13b46ae412bd442d17"),
    ("w12-ac-l7", "c65f2abbb17281b70664fd2ba37d3521e8ca3331358c4093d0a89250bb21ee58"),
    ("w12-ac-l14", "e6b967c150da19fcd79d46fedfce48d8311d217a67cea138c0dacf367056b11e"),
    ("w12-ac-l44", "7321e65a7886634f843344880fd59e67d3c4120c42dcff89747daa2705e3e75d"),
    ("w12-ac-l63", "c43aca1ebe23bd7ff2f7614dd4a6c6bd2975c7cfca8f508024f29cc6a93817c4"),
    ("w12-ac-l193", "ffca872a9aabcdac2e299641a8313c22ad12e73a6b6814e7e4fa14c50f0973d9"),
    ("w12-ac-l233", "3ab5a5dc97d8c244c34257198124b8ab0c72c017a11071474c71fb2207655b3d"),
    ("w12-rules-l115", "0757438a4212bc26a46cccb6c430b3b52ae5a1360cab01a07146dad32a8b3142"),
    ("w12-rules-37-9-9", "efc523ad038510d59fd065d831dc041d79c5659da3cb862011d7c542068557a6"),
    ("w12-ps-l533", "8343ff4c10a6fe89ed97e706e80f7c940c2c3d4dcabc6b48a54f6308d00a1066"),
    ("w12-handoff-l46", "e97d0157d20e3c269f7672a1fc2e452b79b40035a0366805883352c4bd3bfd8b"),
    ("w13-rules-l19-2-tail", "b683f0f3398d106da09a32ce7c3fba2355fae1aac0efda648b80dd795b56fb5b"),
    ("w14-rules-l19-2-p1", "91098b37531fffab7d9cf3cb2d725b472caa3b399ad17d5b2bf06f1eed053e55"),
    ("w15-ac-l3", "345f529f6cccd0eeffb2de7a4cf990b185d17ca0c9e83124655dde6498db88c9"),
    ("w15-ac-l7", "c6a0245c9f57a4377f924de659c0af63641bdf56084d2ef5edad18348a176954"),
    ("w15-ac-l14", "8b0fe89de6637a236c3bfcd2b9e547a0337ff897ff074cfc7a02abe02b036099"),
    ("w15-ac-l44", "265f546226903574a3df966657dee56605119fb165c8e2ade2265637a35df290"),
    ("w15-ac-l63", "fd87f2a26029fe9e9b75bd2b1bd14c567e7c8d1d02f0139b54e3a598727ff1b1"),
    ("w15-ac-l193", "a1eb0904b4982cdab227cb10d4dcc2f0db25120f63e85f7055d33e8e5263176d"),
    ("w15-ac-l233", "7c5b820b14d6325df9dc77b6b814a1595b619539f2947b1c7fa47386810962ac"),
    ("w15-ps-l533", "7915038c8c0c978e32e8749b12a0d1148ef633400ceb089ecab3d7c1da7378cd"),
    ("w15-rules-l778", "b3f5b902c48ecac0784af9baf599d995e0c188962f62ed36fc5048728fb4e271"),
    ("w15-rules-l936", "c09e3b54ec307f9aa0116c68cf1c2e1e75ce2fd5258c1f3eace055378be8c450"),
    ("w15-ps-l533b", "06654a8a749d33bd7d1f5dc92df0d56958d050b8c4c73a45fe96fd8747a86b0e"),
    ("w15-rules-l2313b", "9bb644461472cdda6cafae92d96eb9f68ef2469dcf02b9bee4e35078bab1eb18"),
    ("w15-rules-l1054", "f22f3eb86e1994081962b50c1ed8b461790621602886ac2e8253c0fe45296a3f"),
    ("w16-handoff-l23", "d328157f820ac4f19f4a3328a1ff1b241b2d930e82f424c77dfbd502b4408321"),
    ("w16-handoff-l46", "3e09fada9b53d28c98c16d07b4f73cbe01043916e17bf6b7abc6085e7e8373a8"),
)


def _text() -> str:
    return ARCHIVE.read_text(encoding="utf-8")


def _blocks():
    res = []
    for head, body, end_id in _BLOCK.findall(_text()):
        bid = re.search(r"id=(\S+)", head).group(1)
        sha = re.search(r"sha256=([0-9a-f]{64})", head).group(1)
        res.append((bid, sha, body, end_id))
    return res


def test_begin_end_paired_and_ids_match():
    t = _text()
    begins = _BEGIN.findall(t)
    ends = _END.findall(t)
    assert len(begins) == len(ends) == len(_blocks())
    assert [re.search(r"id=(\S+)", h).group(1) for h in begins] == ends
    for bid, _sha, _body, end_id in _blocks():
        assert bid == end_id, bid


def test_block_ids_unique():
    ids = [b[0] for b in _blocks()]
    assert len(ids) == len(set(ids))


def test_every_block_content_matches_its_sha256():
    for bid, sha, body, _e in _blocks():
        assert hashlib.sha256(body.encode("utf-8")).hexdigest() == sha, bid


def test_id_sha_list_pinned_append_only():
    actual = tuple((b[0], b[1]) for b in _blocks())
    assert len(actual) >= len(PINNED)
    assert actual[: len(PINNED)] == PINNED  # 既有項不得改動、刪除或重排；只能於尾端追加
