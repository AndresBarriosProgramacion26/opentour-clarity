chrome.sidePanel.setPanelBehavior({openPanelOnActionClick:true});
chrome.runtime.onInstalled.addListener(()=>{
  chrome.contextMenus.create({id:'clarity',title:'Check selection in Clarity',contexts:['selection']});
});
chrome.contextMenus.onClicked.addListener(async(info,tab)=>{
  if(info.menuItemId!=='clarity'||!info.selectionText)return;
  await chrome.sidePanel.open({windowId:tab.windowId});
  for(let i=0;i<15;i++){
    try{
      const response=await chrome.runtime.sendMessage({windowId:tab.windowId,selection:info.selectionText});
      if(response==='ok')break;
    }catch{}
    await new Promise(resolve=>setTimeout(resolve,100));
  }
});
