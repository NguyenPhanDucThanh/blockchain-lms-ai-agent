const fs = require('fs');
const path = require('path');
const hre = require('hardhat');

async function main() {
  const Contract = await hre.ethers.getContractFactory("CertificateNFT");
  const contract = await Contract.deploy();
  await contract.waitForDeployment();
  const address = await contract.getAddress();

  console.log("CertificateNFT deployed to:", address);

  const artifactPath = path.join(__dirname, "..", "artifacts", "contracts", "CertificateNFT.sol", "CertificateNFT.json");
  const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));
  const abi = artifact.abi;

  const outDir = path.join(__dirname, "..", "..", "app");
  if (!fs.existsSync(outDir)) fs.mkdirSync(outDir, { recursive: true });
  const meta = { address, abi };
  fs.writeFileSync(path.join(outDir, "contract_meta.json"), JSON.stringify(meta, null, 2));
  console.log("Wrote app/contract_meta.json");
}
main().catch((error) => { console.error(error); process.exitCode = 1; });
