chrome.windows.getCurrent().then(current=>{
  chrome.runtime.onMessage.addListener((data,sender,respond)=>{
    if(sender.id!==chrome.runtime.id || data.windowId!==current.id)return;
    respond('ok');
    if(!$('s').value || confirm('Replace the current draft with this selection?')){
      $('s').value=data.selection;
      $('s').dispatchEvent(new Event('input'));
    }
  });
});
