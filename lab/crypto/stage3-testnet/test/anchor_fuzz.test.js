// LedgerAnchor + fuzz (בדיקות מבוססות תכונות, אקראיות עם seed קבוע) ל-BridgeGate.
const { expect } = require("chai");
const { ethers } = require("hardhat");
const { time } = require("@nomicfoundation/hardhat-network-helpers");

const E = (n) => ethers.parseEther(String(n));
let seed = 27;
const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2 ** 31) / 2 ** 31);

describe("LedgerAnchor", () => {
  async function dep() {
    const [owner, pub, mallory] = await ethers.getSigners();
    const a = await (await ethers.getContractFactory("LedgerAnchor")).deploy(owner.address);
    await a.setPublisher(pub.address, true);
    return { a, owner, pub, mallory, id: ethers.id("ashdod-city-ledger") };
  }
  it("עיגון תקין והיסטוריה", async () => {
    const { a, pub, id } = await dep();
    await a.connect(pub).anchor(id, ethers.id("h1"), 10);
    await a.connect(pub).anchor(id, ethers.id("h2"), 20);
    expect(await a.count(id)).to.equal(2);
    expect((await a.latest(id)).head).to.equal(ethers.id("h2"));
    expect((await a.at(id, 0)).seq).to.equal(10);
  });
  it("צוות אדום: זר לא מעגן, seq לא יורד, head ריק נדחה", async () => {
    const { a, pub, mallory, id } = await dep();
    await expect(a.connect(mallory).anchor(id, ethers.id("x"), 1)).to.be.revertedWithCustomError(a, "NotPublisher");
    await a.connect(pub).anchor(id, ethers.id("h1"), 10);
    await expect(a.connect(pub).anchor(id, ethers.id("h0"), 10)).to.be.revertedWithCustomError(a, "SeqNotIncreasing");
    await expect(a.connect(pub).anchor(id, ethers.ZeroHash, 11)).to.be.revertedWithCustomError(a, "EmptyHead");
    await expect(a.connect(mallory).setPublisher(mallory.address, true)).to.be.revertedWithCustomError(a, "OwnableUnauthorizedAccount");
  });
  it("אין דרך לשלוח אליו כסף", async () => {
    const { a, owner } = await dep();
    await expect(owner.sendTransaction({ to: await a.getAddress(), value: 1 })).to.be.reverted;
  });
});

describe("Fuzz: BridgeGate invariants (300 פעולות אקראיות)", () => {
  it("סך המשיכות ≤ תקרות, אין nonce כפול, יתרה לא שלילית", async function () {
    this.timeout(120000);
    const S = await ethers.getSigners();
    const [treasury, guardian, signer] = S;
    const users = S.slice(3, 9);
    const token = await (await ethers.getContractFactory("CityToken")).deploy(treasury.address, guardian.address);
    const gate = await (await ethers.getContractFactory("BridgeGate")).deploy(await token.getAddress(), treasury.address, signer.address, guardian.address, E(100), E(300));
    const funded = E(5000);
    await token.connect(treasury).transfer(await gate.getAddress(), funded);
    await gate.connect(treasury).setEnabled(true);
    for (const u of users) await gate.connect(treasury).setKyc(u.address, true);
    const net = await ethers.provider.getNetwork();
    const domain = { name: "EshBridgeGate", version: "1", chainId: net.chainId, verifyingContract: await gate.getAddress() };
    const types = { Claim: [{ name: "user", type: "address" }, { name: "amount", type: "uint256" }, { name: "nonce", type: "uint256" }, { name: "deadline", type: "uint256" }] };
    const used = new Set(); let paid = 0n; const log = [];
    for (let k = 0; k < 300; k++) {
      const u = users[Math.floor(rnd() * users.length)];
      const amt = E(Math.floor(rnd() * 120));
      const nonce = Math.floor(rnd() * 40);
      if (rnd() < 0.25) await time.increase(Math.floor(rnd() * 6 * 3600));
      const dl = (await time.latest()) + 3600;
      const forge = rnd() < 0.1;
      const sig = await (forge ? S[10] : signer).signTypedData(domain, types, { user: u.address, amount: amt, nonce, deadline: dl });
      try {
        await gate.connect(u).claim(amt, nonce, dl, sig);
        const key = u.address + ":" + nonce;
        expect(used.has(key), "nonce reused").to.equal(false);
        expect(forge, "forged signature accepted").to.equal(false);
        used.add(key); paid += amt; log.push([await time.latest(), u.address, amt]);
      } catch (e) { if (e.message.includes("nonce reused") || e.message.includes("forged")) throw e; }
      // invariant: per user & global ≤ caps in any 24h window
      expect(await gate.usedLast24h(u.address)).to.be.lte(E(100));
      expect(await gate.globalUsedLast24h()).to.be.lte(E(300));
    }
    expect(await token.balanceOf(await gate.getAddress())).to.equal(funded - paid);
    // invariant from our own log: no 24h window (any start) exceeds the global cap by more than one hour-bucket of slack
    for (const [t0] of log) {
      const s = log.filter(([t]) => t >= t0 && t < t0 + 23 * 3600).reduce((a, [, , x]) => a + x, 0n);
      expect(s).to.be.lte(E(300));
    }
  });
});
