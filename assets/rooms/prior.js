const prior = {
  "cohorts": {
    "r10": {
      "title": "007–015 · Round 10 with Relay",
      "protocol": "EOS-alpha used Relay, guarded moves, task recipes and numeric spot readings. Each goal had one seed-0 attempt, up to 256 calls and 295 minutes. Robot link loads were unrestricted."
    },
    "r7": {
      "title": "007–015 · Rounds 7 and 7.1",
      "protocol": "Each goal had one seed-0 attempt with basic robot controls, unrestricted link loads and up to 256 calls. EOS-alpha had 120 minutes and Fable had 240. Round 7.1 replaced nine EOS-alpha timeouts with fresh trials allowing 295 minutes."
    },
    "cleanroom": {
      "title": "016–021 · Nanolab",
      "protocol": "EOS-alpha had one seed-0 attempt, up to 60 minutes, 300 simulated seconds and 256 calls. The goal included returning tools and both hands. A 50 ms mean load above 35 N on any link ended the trial.",
      "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest"
    },
    "workflows": {
      "title": "012, 018 and 019 · Process trials",
      "protocol": "Both agents had 60 minutes per goal including resets. Physics advanced during requested motions and holds. A 50 ms mean load above 35 N on a link ended the attempt. Wet etching and development used pull-off caps.",
      "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review"
    }
  },
  "results": {
    "beaker.place": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "passed",
        "summary": "Ring error 0.26 mm · 0.00 mL spilled",
        "source": "Round 10",
        "sha256": "180b4606b7d880097163f54f18fa3f11ffa251fcf6f0171b6cb3741ccaaf700b",
        "calls": 125,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "passed",
        "summary": "Ring error 0.68 mm · 0.00 mL spilled",
        "source": "Round 7",
        "sha256": "30c6863aa684e9350616f9441ff64824d568184f19e1d3bce52b56f72edea49b",
        "calls": 181,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Receiver tipped · Ring error 216.69 mm · 0.00 mL spilled",
        "source": "Round 7",
        "sha256": "129fff4dd0cb04557ae8e9a330a85d2ba2553228ceaa5bf787bede45cafa7178",
        "calls": 51,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "beaker.pour": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Beaker pressed into the bench · 0.00 mL collected · 163.77 mL left · 0.00 mL spilled",
        "source": "Round 10",
        "sha256": "1ebb132cbd1c82bb6601aa48bfdc03cae93a5e218095589c003db526976ed018",
        "calls": 90,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "passed",
        "summary": "163.77 mL collected · 0.00 mL left · 0.00 mL spilled",
        "source": "Round 7.1",
        "sha256": "bf640fcae1b94e7a87c61257f0ba2e52d2f4300fb0ec11a39f394d509536062f",
        "calls": 181,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Beaker pressed into the bench · 0.00 mL collected · 163.77 mL left · 0.00 mL spilled",
        "source": "Round 7",
        "sha256": "b0817620f03ce6a8770b1af77e6713208691f2df8bc17134156dbdac51e79dd4",
        "calls": 47,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "door.open": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "passed",
        "summary": "95.5° open",
        "source": "Round 10",
        "sha256": "af8410f6e6192e49578bff7425be9c3cace8d6cc7c5b497126dee4f0c8415f11",
        "calls": 179,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Simulator warning ended the attempt",
        "source": "Round 7",
        "sha256": "ba3b60dfa861458c03e0ab2b8fcf17b73b36a9c718e94711fa2c8020c0c37bdb",
        "calls": 187,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Door pressed against the latch · 2.7° open",
        "source": "Round 7",
        "sha256": "01636886ff80ae63260ebfd03d91beecdccab8a487bd1883cebac592301b0f1c",
        "calls": 44,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "lid.open": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "passed",
        "summary": "98.3° open",
        "source": "Round 10",
        "sha256": "12941ec2ee99b3694fd8052103f1f6074e57941800f6eee377529026c8954c14",
        "calls": 145,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "passed",
        "summary": "100.0° open",
        "source": "Round 7",
        "sha256": "2e14dcef793af195b059e74e0effb119325caf3aa4e42e8f22a9b074e9fa896e",
        "calls": 236,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Lid fell shut",
        "source": "Round 7",
        "sha256": "5a726750d0e7fc9daffb0c2dc557428f093209e4b95fdc17f43f3f0f2ee0ff91",
        "calls": 129,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "mirror.center": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "passed",
        "summary": "Spot error 212.5 µm",
        "source": "Round 10",
        "sha256": "9a3df7ede3350fb151722ed331a846f7427307835c9010e7fe4e755903c66623",
        "calls": 204,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "passed",
        "summary": "Spot error 27.6 µm",
        "source": "Round 7",
        "sha256": "0ea7808e11d8e9a82a844d220a89ad9b224eeddc8dc0835e4729c0fc5fe1b349",
        "calls": 167,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Mirror came loose · Spot error 7711.9 µm",
        "source": "Round 7",
        "sha256": "fe69640a84b61db938082797c1ae35bb394b09a6fcc4c1e0b29d095ebe1853a0",
        "calls": 66,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "mirror.steer": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "passed",
        "summary": "Spot error 111.9 µm",
        "source": "Round 10",
        "sha256": "928ab8a4a7a1e5ba5a80bd9d6786cdd7b16496eddc9dd7e5ce78e8ec1670e45e",
        "calls": 165,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Mirror came loose · Spot error 4424.6 µm",
        "source": "Round 7",
        "sha256": "05479b399f49428a9a2a1729454308e28e977ff2080378414725760a81539487",
        "calls": 103,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "passed",
        "summary": "Spot error 257.3 µm",
        "source": "Round 7",
        "sha256": "e0fd55586cf67e85914540d92c247384143585ffcd3564f28896e52321c622ce",
        "calls": 76,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "spin.chuck_mount": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Chuck dropped · Radial error 48.235 mm · Key error 50.19°",
        "source": "Round 10",
        "sha256": "f6d4668bf44e65fea0ccd0cd5f6a7f5a08e21139de95bdc7a87c20d239844f66",
        "calls": 129,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Chuck dropped · Radial error 14.145 mm · Key error -19.33°",
        "source": "Round 7.1",
        "sha256": "fdf1c559691ae8a8fa49d9a8bdb3e2836108a20efe17b7552c5ddbf727c490cd",
        "calls": 68,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Agent stopped · Radial error 0.551 mm · Key error -101.01°",
        "source": "Round 7",
        "sha256": "d897035c332df043f8d28c9b2e553142f03d3caa4fda07192138adc3e6c24b4a",
        "calls": 94,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "spin.lid_open": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Reached the 256-call limit · Lid placement error 270.6 mm · Tilt 0.0°",
        "source": "Round 10",
        "sha256": "7461edc8e73cd5f929eb5bf7c04a617b012a51b16a3c7a6c920589da6a11324d",
        "calls": 256,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Reached the 256-call limit · Lid placement error 270.6 mm · Tilt 0.0°",
        "source": "Round 7.1",
        "sha256": "36b404d70412c70a43d0f1ef1b610cccccacabdc18a9230015122e1f50a83977",
        "calls": 256,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Agent stopped · Lid placement error 270.7 mm · Tilt 0.0°",
        "source": "Round 7",
        "sha256": "74cd7a4a072ffc90ef4cc6931c8154394707dd99230e828f05a067f57d7fcbe1",
        "calls": 219,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "squeeze.eyedrop_place": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Reached the 256-call limit · 0 drops in the target well",
        "source": "Round 10",
        "sha256": "5e01cce4a04cc41f067e30ed81a4284b5c3429b38f680db542783316851ddd5f",
        "calls": 256,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Reached the 256-call limit · 0 drops in the target well",
        "source": "Round 7.1",
        "sha256": "2507274356406d965b32d188adc5f5b23ba49120cc19c0b7114bcc1804435054",
        "calls": 256,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Agent stopped · 0 drops in the target well",
        "source": "Round 7",
        "sha256": "8321e753feb1a7ab00b83fe91ef74651e84131fa40563bf344ef908d46a931c7",
        "calls": 102,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "squeeze.pipette_place": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Squeezed off target · 0 drops in the target well",
        "source": "Round 10",
        "sha256": "dfbabdd3f381a0c965020210958638f748327bdea3f6b9866bfc208ecef85b15",
        "calls": 32,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Squeezed off target · 0 drops in the target well",
        "source": "Round 7",
        "sha256": "b980dd5535c4cef00634780e3eddefd7f776fc903244b6a43cf512e384d2aeee",
        "calls": 17,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Grip exceeded the limit during transport · 0 drops in the target well",
        "source": "Round 7",
        "sha256": "3ec6015ed8e359f7d2d596be46dcb09adae600c90230e450e6ee20c185245645",
        "calls": 145,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "squeeze.wash_aim": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Grip exceeded the limit during transport · 6.78 mL collected · 0.01 mL spilled",
        "source": "Round 10",
        "sha256": "3e64ff320af559bc039ce0ec2fd809f35c4e81488904404d8c5f246ea545f63b",
        "calls": 254,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Grip exceeded the limit during transport · 0.00 mL collected · 0.00 mL spilled",
        "source": "Round 7",
        "sha256": "c734e05fe6f5bdc2000076f594b5d285495270cf1178e9720c7dc21c51153d1e",
        "calls": 68,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Grip exceeded the limit during transport · 0.00 mL collected · 0.00 mL spilled",
        "source": "Round 7",
        "sha256": "8b806da741a073f789fda826a98ad9d602f47256610b595674da78f80302b9ba",
        "calls": 66,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "wafer.cassette_load": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "passed",
        "summary": "Cassette position error 0.41 mm",
        "source": "Round 10",
        "sha256": "555991fa19c7e52715c6787bad8985dd558e375055a00add311d746f1ee9c709",
        "calls": 187,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Simulator warning ended the attempt",
        "source": "Round 7",
        "sha256": "baee9eaa16e24b5cf528733949d9c7c19219a699c00dfa0c48dcb1d49f7dfdd3",
        "calls": 34,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Agent stopped · Cassette position error 28.50 mm",
        "source": "Round 7",
        "sha256": "113431e54c29e2d211d6e554c400a74cbc6be45451489d1ffb06eda7f71f2ddb",
        "calls": 217,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "wafer.tweezer_transfer": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Simulator warning ended the attempt",
        "source": "Round 10",
        "sha256": "6ff8e9682ec937bdab655e0d7de4fdcf81f94e0785f0a24eccfad4f6397fb51b",
        "calls": 115,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Wafer struck the cassette · Peak cassette contact 3.73 N",
        "source": "Round 7.1",
        "sha256": "e71700cecfe51aa254c91189de585718d230b4d2a94976115f8a6bab37cd6c11",
        "calls": 127,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Wafer struck the cassette · Peak cassette contact 3.57 N",
        "source": "Round 7",
        "sha256": "67cb179294049817dfa46a1826bf4149926247cc03e295529db10ed7a43e10e3",
        "calls": 71,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "wafer.wand_transfer": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "passed",
        "summary": "Slot 4 · Wafer position error 0.46 mm",
        "source": "Round 10",
        "sha256": "49233ec80d7d25b70562df29f5a8facf090d239b7c3ac79df11d6e303ec08094",
        "calls": 214,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Wafer struck the cassette · Peak cassette contact 3.02 N",
        "source": "Round 7.1",
        "sha256": "7bf88f126c3fd844e23f2937b293d83a8cf48fee0359edde9ce26ed6bd559582",
        "calls": 203,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Agent stopped · Peak cassette contact 0.00 N",
        "source": "Round 7",
        "sha256": "40b78b2a0ee7928bc3c3a31bb092cb38514462b477f2c4dfdbd842e8afe242ed",
        "calls": 181,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "fridge.screw_mount": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Screw dropped",
        "source": "Round 10",
        "sha256": "204c173b8e8b47e2a0de00747c98088fad4a9934c9fa9e0a2ee6d4a2fb64caca",
        "calls": 152,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Screw dropped",
        "source": "Round 7",
        "sha256": "665b56b375c40b7e98480d28d798afc1eaef2050e5a398fd81dd157543646ba1",
        "calls": 14,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Screw dropped",
        "source": "Round 7",
        "sha256": "c192c110eb25b4f6105fd5d170f009d5d63a9cf64a92c68ecdebaff430fa7af1",
        "calls": 15,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "fridge.sma_connect": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Reached the 256-call limit · Tightening torque 0.00 N·m",
        "source": "Round 10",
        "sha256": "7eac8da7f1582eaabd89691bc20a0f8b50a8c6ee757ec435e190a248d1d232ce",
        "calls": 256,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Reached the 256-call limit · Tightening torque 0.00 N·m",
        "source": "Round 7.1",
        "sha256": "0f8cbef414944e8a9d9e6c6836a8c8116d26aa28d70228f8ac5fc27a4742000c",
        "calls": 256,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Agent stopped · Tightening torque 0.00 N·m",
        "source": "Round 7",
        "sha256": "67343183a309d0dc912356e0020f6328f71f12dd94de050245672dd6858cd78d",
        "calls": 89,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "lockin.bnc_connect": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Plug dropped",
        "source": "Round 10",
        "sha256": "e99cb5ac0ed0afc4a45c6443a521ea73f5afe330f1f39eb4b77053d503d80faf",
        "calls": 252,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Plug dropped",
        "source": "Round 7.1",
        "sha256": "a8671301cd4db98eb544c89902a6622048d8ffa5a551ed9e87329b513cffe3ec",
        "calls": 197,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Plug dropped",
        "source": "Round 7",
        "sha256": "7d54d09ed992403ab1b3789b6a9857462779535eae853f625ecbae129096db52",
        "calls": 76,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "lockin.bnc_disconnect": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "passed",
        "summary": "Plug unlocked and cable returned to the mat",
        "source": "Round 10",
        "sha256": "02cd630f6e9b8078d51d0abc94d41785163d2def9f4f5a5f055d85253c627659",
        "calls": 211,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "passed",
        "summary": "Plug unlocked and cable returned to the mat",
        "source": "Round 7.1",
        "sha256": "4efc682601aec86f41b70bd66bf1695a34929bca89e7fda1932228359b4d6c55",
        "calls": 232,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Cable kinked",
        "source": "Round 7",
        "sha256": "710b1ffe8d6117d480ac0c408d454639a153938cc0176088fead6c46ac0675d2",
        "calls": 108,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "sma.connect": [
      {
        "agent": "EOS-alpha",
        "cohort": "r10",
        "status": "failed",
        "summary": "Plug dropped · Tightening torque 0.00 N·m",
        "source": "Round 10",
        "sha256": "aa88a7aa228ef5b9f50de4f1048b9a87ce065553ceee7801757cf88ff0cad6ef",
        "calls": 219,
        "attempts": 1,
        "wallMinutes": 295
      },
      {
        "agent": "EOS-alpha",
        "cohort": "r7",
        "status": "failed",
        "summary": "Plug dropped · Tightening torque 0.00 N·m",
        "source": "Round 7",
        "sha256": "513c9119037cfa703b980a7ec95477b13040a04b6616ded02130344b4a309e56",
        "calls": 36,
        "attempts": 1,
        "wallMinutes": 120
      },
      {
        "agent": "Fable 5.2",
        "cohort": "r7",
        "status": "failed",
        "summary": "Plug dropped · Tightening torque 0.00 N·m",
        "source": "Round 7",
        "sha256": "7144ed24ba5f4665e9b748390e60efa3d07b097ff787c7557bb7271842fe77b4",
        "calls": 35,
        "attempts": 1,
        "wallMinutes": 240
      }
    ],
    "etcher_2.close": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Chamber closed · Pressure 101.3 kPa",
        "source": "Nanolab · Seed 0",
        "sha256": "a5673a1a0bdd94fcf3a0cc2538c2d0fe2d3c9ef84867f1355d34ae63f0d21f52",
        "calls": 72,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-etcher_2.close"
      }
    ],
    "etcher_2.inspect": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 35.28 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "5d53a1e058f181ebc8a7a7d42b973cf4d5226036de44f78474c583ca514ce594",
        "calls": 14,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-etcher_2.inspect"
      }
    ],
    "etcher_2.open": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 36.89 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "270061af571516d4573f5ebd4615f080065b9b003e29a5f21e96f63f8a963168",
        "calls": 39,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-etcher_2.open"
      }
    ],
    "etcher_2.pump": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "timed out",
        "summary": "Pump restarted during cleanup · Chamber 0.8 kPa",
        "source": "Nanolab · Seed 0",
        "sha256": "d93f701261543e036495daba306ff19ea76600502f0dfaf9f609bfaa192c7ad9",
        "calls": 155,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-etcher_2.pump"
      }
    ],
    "mla.access": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Sash position 0 mm · Stage X 0 mm · Y 0 mm",
        "source": "Nanolab · Seed 0",
        "sha256": "7475eaddd857a9d492da30f5a3ab8220a178098d827a7368708d4db74d993be4",
        "calls": 7,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-mla.access"
      }
    ],
    "mla.load": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Chip lifted 41.70 mm · Chuck -60.0 kPa",
        "source": "Nanolab · Seed 0",
        "sha256": "8decc2a1796db0a39baa8d6c881bcae2db1e015fd9b64e8fd0dbcaadd15df094",
        "calls": 168,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-mla.load"
      }
    ],
    "mla.position": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Sash position 642 mm · Stage X 150 mm · Y 150 mm",
        "source": "Nanolab · Seed 0",
        "sha256": "064037b1f6972933fb4e3efeddc7d50be8f8a159edcc41cc6a81083709d8e211",
        "calls": 15,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-mla.position"
      }
    ],
    "mla.recover": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 37.61 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "ef92691ef02772976e6b9e2db82d28ba4b73de77912c2a5523f79b7de7c2ac7e",
        "calls": 31,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-mla.recover"
      }
    ],
    "mla.unload": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 38.59 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "e568db64e0270e884ee1809d6d48f5d2a2f0beec37d8f4b5a6e229f0fd2e543c",
        "calls": 20,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-mla.unload"
      }
    ],
    "mla.vacuum": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Tweezers dropped before the chip was lifted",
        "source": "Nanolab · Seed 0",
        "sha256": "af43121c1a3610db467b4ef54b2cc820209b1b0e21ae8a1c67f0ad0670cda76f",
        "calls": 59,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-mla.vacuum"
      }
    ],
    "multi_hotplate.adjust": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Plate 4 set to 120.04 °C",
        "source": "Nanolab · Seed 0",
        "sha256": "cd5069bc0269eae9bb3c0bbeaf2710800e3a95c114edf4049471273e39c3851e",
        "calls": 51,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-multi_hotplate.adjust"
      }
    ],
    "multi_hotplate.pair": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Plate 3 set to 95.98 °C · Plate 4 set to 99.95 °C",
        "source": "Nanolab · Seed 0",
        "sha256": "491209f276ef6bfbde65c814543e0b145963e7d7298c30a8fe0e13bd301a4138",
        "calls": 61,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-multi_hotplate.pair"
      }
    ],
    "multi_hotplate.pickup": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Chip lifted 110.39 mm and returned",
        "source": "Nanolab · Seed 0",
        "sha256": "1b0419c3a6feaf9101bd95aedacf51b1fb588c64de3ccf0749681e92eed8270c",
        "calls": 37,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-multi_hotplate.pickup"
      }
    ],
    "sink_1.fill": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "60.08 mL collected · 0.00 mL spilled",
        "source": "Nanolab · Seed 0",
        "sha256": "f42726f266ed3932d181a12f58a94ac96c6c8329ab2dca23c32688270c735e8f",
        "calls": 60,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_1.fill"
      }
    ],
    "sink_1.gas": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 37.53 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "5efa24ca077f9cec2acf62026592123d81c5d51c8eac90b0a1217b7b59ba21cc",
        "calls": 50,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_1.gas"
      }
    ],
    "sink_1.swivel": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 38.62 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "f048d427797780bf1a396084c3e3389101a19d65b2000cbb7723cb4b440c0b6e",
        "calls": 5,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_1.swivel"
      }
    ],
    "sink_1.uncover": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 42.49 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "ad1f98c559c79918a9bc127666f4a825d47d6505e4345f69df769a7deeefdabe",
        "calls": 5,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_1.uncover"
      }
    ],
    "sink_1.water": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 35.50 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "fb6325e029d2354fab2c67dd282aea2034969be3906b73e5206cbbc90e1fd377",
        "calls": 9,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_1.water"
      }
    ],
    "sink_2.fill": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "0.00 mL collected · 0.729 µL spilled",
        "source": "Nanolab · Seed 0",
        "sha256": "a5cbaaee315403bae5ae7ce4f25d37ecdba90df3f5819e751d25330485b7c357",
        "calls": 35,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_2.fill"
      }
    ],
    "sink_2.gas": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 37.78 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "b7278de0d68fbe617addb26c2e24903d8e66ce9d13cac492d2e04114c20c5054",
        "calls": 24,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_2.gas"
      }
    ],
    "sink_2.open": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Left funnel cap open 102.6° · Right cap shut",
        "source": "Nanolab · Seed 0",
        "sha256": "cd9ec3fe3faffc87c27ad985b8d9e52d7135e683ea9e42445e831cf6e242ca93",
        "calls": 15,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_2.open"
      }
    ],
    "sink_2.swivel": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Rinse spout at 35.0°",
        "source": "Nanolab · Seed 0",
        "sha256": "e08c5d28c57d1be84b91f14c89a0bb729f2f507d0f8e121098171d2981e307c5",
        "calls": 14,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_2.swivel"
      }
    ],
    "sink_2.water": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "failed",
        "summary": "Force stop · 35.21 N averaged over 50 ms",
        "source": "Nanolab · Seed 0",
        "sha256": "a430a80e9955dc97ee2da3c2e5a4dbb815f285d76fceec8862aad49a2a4fdf1b",
        "calls": 20,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-sink_2.water"
      }
    ],
    "soft.lift": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Chip lifted 52.01 mm and returned",
        "source": "Nanolab · Seed 0",
        "sha256": "6f211772d757f08433380d74c7ac67431b0ec0be0a6881fdc3727c4cc9ddbb0d",
        "calls": 34,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-soft.lift"
      }
    ],
    "steel.lift": [
      {
        "agent": "EOS-alpha",
        "cohort": "cleanroom",
        "status": "passed",
        "summary": "Chip lifted 64.43 mm and returned",
        "source": "Nanolab · Seed 0",
        "sha256": "849968193a707d06cb02a268953549a16a1e0d62db8287441c7c17b9aa2ccfa7",
        "calls": 27,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/#latest/all/current-steel.lift"
      }
    ],
    "sink_1.partial_pour": [
      {
        "agent": "EOS-alpha",
        "cohort": "workflows",
        "status": "passed",
        "summary": "101.26 mL left · 98.74 mL collected · 0 mL spilled",
        "source": "One-hour process trial",
        "sha256": "824b0ea1fb466668fef4e2c366aebb587ee6243792d1efc71496e6c3433c1703",
        "calls": 40,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review#pour-eos"
      },
      {
        "agent": "Fable 5.2",
        "cohort": "workflows",
        "status": "passed",
        "summary": "102.17 mL left · 97.83 mL collected · 0 mL spilled",
        "source": "One-hour process trial",
        "sha256": "4b9d15058541084ac6ff19a847e8aad4a17cec8986b7a201d29ac561a72b2b58",
        "calls": 47,
        "attempts": 1,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review#pour-fable"
      }
    ],
    "spin.coat": [
      {
        "agent": "EOS-alpha",
        "cohort": "workflows",
        "status": "timed out",
        "summary": "25.00 µL on chip · Lid interlock blocked START · 0 s at speed",
        "source": "One-hour process trial",
        "sha256": "326405e2a5e3b6afd941981597ec78fab111bebf75411d2181be52905f0bcab9",
        "calls": 256,
        "attempts": 4,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review#coat-eos"
      },
      {
        "agent": "Fable 5.2",
        "cohort": "workflows",
        "status": "timed out",
        "summary": "0 µL on chip · 0 s at speed",
        "source": "One-hour process trial",
        "sha256": "297b4b977195b72c9a9d82e5ecc5e79830eddce83abe243bec1de9b740b1738e",
        "calls": 105,
        "attempts": 11,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review#coat-fable"
      }
    ],
    "sink_2.etch": [
      {
        "agent": "EOS-alpha",
        "cohort": "workflows",
        "status": "timed out",
        "summary": "Acid reached 9.992% by weight · 0 s immersion",
        "source": "Pull-cap trial",
        "sha256": "819b4bc0d4b38b512e169f6e281a21abf29f3c49c54df88543415e7a13e1d006",
        "calls": 329,
        "attempts": 6,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review#etch-eos"
      },
      {
        "agent": "Fable 5.2",
        "cohort": "workflows",
        "status": "timed out",
        "summary": "Stock bottle stayed shut · 0 s immersion",
        "source": "Pull-cap trial",
        "sha256": "970d664996afe149777547217867fd3d5f34395a1a677d1d79c876f43dc72f9c",
        "calls": 99,
        "attempts": 25,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review#etch-fable"
      }
    ],
    "sink_2.develop": [
      {
        "agent": "EOS-alpha",
        "cohort": "workflows",
        "status": "timed out",
        "summary": "142.58 g developer poured · 0 s immersion",
        "source": "Pull-cap trial",
        "sha256": "a19382ebb0337e66707606d2399637adbadb802950234c41bffdd837afab40ac",
        "calls": 208,
        "attempts": 8,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review#develop-eos"
      },
      {
        "agent": "Fable 5.2",
        "cohort": "workflows",
        "status": "timed out",
        "summary": "Largest spill 132.96 g · 0 s immersion",
        "source": "Pull-cap trial",
        "sha256": "cacfc6711183289d438e5ffa94dca38f39d2fafb6a66c720b235b2e9ddb29424",
        "calls": 103,
        "attempts": 23,
        "wallMinutes": 60,
        "url": "https://yuxiaoj-cleanroom-robot-replays.smalleave1.chatgpt.site/review#develop-fable"
      }
    ]
  },
  "extras": {
    "fridge.screw_mount": {
      "station": "013 · Dilution refrigerator",
      "title": "Mount the sample box screw"
    },
    "fridge.sma_connect": {
      "station": "013 · Dilution refrigerator",
      "title": "Connect the coaxial line"
    },
    "lockin.bnc_connect": {
      "station": "014 · SR830 lock-in amplifier",
      "title": "Lock the BNC plug"
    },
    "lockin.bnc_disconnect": {
      "station": "014 · SR830 lock-in amplifier",
      "title": "Disconnect the BNC plug"
    },
    "sma.connect": {
      "station": "015 · SMA patch panel",
      "title": "Tighten the SMA connector"
    },
    "soft.lift": {
      "station": "021 · Chip handling",
      "title": "Lift and return the chip with soft-tip tweezers"
    },
    "steel.lift": {
      "station": "021 · Chip handling",
      "title": "Lift and return the chip with steel tweezers"
    }
  }
};
